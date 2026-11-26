#include "stdafx.h"
#include "IPCClient.h"

#include <string>

namespace {
	constexpr DWORD PipeOperationTimeoutMs = 2000;

	struct EventHandle
	{
		HANDLE handle = nullptr;
		EventHandle() : handle(CreateEventA(nullptr, TRUE, FALSE, nullptr)) { }
		~EventHandle() { if (handle) CloseHandle(handle); }
		EventHandle(const EventHandle&) = delete;
		EventHandle& operator=(const EventHandle&) = delete;
	};
}

std::string WStringToString(const std::wstring& wstr)
{
	int size_needed = WideCharToMultiByte(CP_UTF8, 0, &wstr[0], (int)wstr.size(), nullptr, 0, nullptr, nullptr);
	std::string str_to(size_needed, 0);
	WideCharToMultiByte(CP_UTF8, 0, &wstr[0], (int)wstr.size(), &str_to[0], size_needed, nullptr, nullptr);
	return str_to;
}

static std::string LastErrorString(DWORD lastError)
{
	LPWSTR buffer = nullptr;
	size_t size = FormatMessageW(
		FORMAT_MESSAGE_ALLOCATE_BUFFER | FORMAT_MESSAGE_FROM_SYSTEM | FORMAT_MESSAGE_IGNORE_INSERTS,
		nullptr, lastError, MAKELANGID(LANG_NEUTRAL, SUBLANG_DEFAULT), (LPWSTR)&buffer, 0, nullptr
	);
	std::wstring message(buffer, size);
	LocalFree(buffer);
	return WStringToString(message);
}

static std::runtime_error PipeError(const char* operation, DWORD lastError)
{
	return std::runtime_error(
		std::string(operation) + ". Error " + std::to_string(lastError) + ": " + LastErrorString(lastError)
	);
}

static void FinishOverlappedOperation(HANDLE pipe, OVERLAPPED& overlapped, DWORD& bytes, const char* operation)
{
	DWORD wait = WaitForSingleObject(overlapped.hEvent, PipeOperationTimeoutMs);
	if (wait == WAIT_TIMEOUT)
	{
		CancelIoEx(pipe, &overlapped);
		WaitForSingleObject(overlapped.hEvent, PipeOperationTimeoutMs);
		throw std::runtime_error(std::string(operation) + " timed out");
	}
	if (wait != WAIT_OBJECT_0)
	{
		throw PipeError(operation, GetLastError());
	}
	if (!GetOverlappedResult(pipe, &overlapped, &bytes, FALSE))
	{
		throw PipeError(operation, GetLastError());
	}
}

IPCClient::~IPCClient()
{
	if (pipe && pipe != INVALID_HANDLE_VALUE)
		CloseHandle(pipe);
}

void IPCClient::Connect()
{
	for (int attempt = 0; attempt < 20 && pipe == INVALID_HANDLE_VALUE; ++attempt)
	{
		WaitNamedPipeA(pipeName.c_str(), 100);
		pipe = CreateFileA(pipeName.c_str(), GENERIC_READ | GENERIC_WRITE, 0, 0, OPEN_EXISTING, FILE_FLAG_OVERLAPPED, 0);
		if (pipe != INVALID_HANDLE_VALUE)
			break;

		DWORD lastError = GetLastError();
		if (lastError != ERROR_FILE_NOT_FOUND && lastError != ERROR_PIPE_BUSY)
		{
			throw PipeError("Error opening IPC pipe", lastError);
		}
		Sleep(25);
	}

	if (pipe == INVALID_HANDLE_VALUE)
	{
		throw std::runtime_error("Space Calibrator driver unavailable. Make sure SteamVR is running, and the Space Calibrator addon is enabled in SteamVR settings.");
	}

	DWORD mode = PIPE_READMODE_MESSAGE;
	if (!SetNamedPipeHandleState(pipe, &mode, 0, 0))
	{
		DWORD lastError = GetLastError();
		throw std::runtime_error("Couldn't set pipe mode. Error " + std::to_string(lastError) + ": " + LastErrorString(lastError));
	}

	auto response = SendBlocking(protocol::Request(protocol::RequestHandshake));
	if (response.type != protocol::ResponseHandshake || response.protocol.version != protocol::Version)
	{
		throw std::runtime_error(
			"Incorrect driver version installed, try reinstalling Space Calibrator. (Client: " +
			std::to_string(protocol::Version) +
			", Driver: " +
			std::to_string(response.protocol.version) +
			")"
		);
	}
}

protocol::Response IPCClient::SendBlocking(const protocol::Request &request)
{
	Send(request);
	return Receive();
}

void IPCClient::Send(const protocol::Request &request)
{
	EventHandle event;
	if (!event.handle)
		throw PipeError("Error creating IPC event", GetLastError());

	OVERLAPPED overlapped = {};
	overlapped.hEvent = event.handle;

	DWORD bytesWritten = 0;
	BOOL success = WriteFile(pipe, &request, sizeof request, &bytesWritten, &overlapped);
	if (!success)
	{
		DWORD lastError = GetLastError();
		if (lastError != ERROR_IO_PENDING)
			throw PipeError("Error writing IPC request", lastError);

		FinishOverlappedOperation(pipe, overlapped, bytesWritten, "Error writing IPC request");
	}

	if (bytesWritten != sizeof request)
	{
		throw std::runtime_error("Invalid IPC request write. Error SIZE_MISMATCH, wrote size " + std::to_string(bytesWritten));
	}
}

protocol::Response IPCClient::Receive()
{
	protocol::Response response(protocol::ResponseInvalid);
	EventHandle event;
	if (!event.handle)
		throw PipeError("Error creating IPC event", GetLastError());

	OVERLAPPED overlapped = {};
	overlapped.hEvent = event.handle;

	DWORD bytesRead = 0;
	BOOL success = ReadFile(pipe, &response, sizeof response, &bytesRead, &overlapped);
	if (!success)
	{
		DWORD lastError = GetLastError();
		if (lastError != ERROR_IO_PENDING)
			throw PipeError("Error reading IPC response", lastError);

		FinishOverlappedOperation(pipe, overlapped, bytesRead, "Error reading IPC response");
	}

	if (bytesRead != sizeof response)
	{
		throw std::runtime_error("Invalid IPC response. Error SIZE_MISMATCH, got size " + std::to_string(bytesRead));
	}

	return response;
}
