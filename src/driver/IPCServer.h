#pragma once

#include "Protocol.h"

#include <atomic>
#include <thread>
#include <set>
#include <mutex>
#include <string>

#define WIN32_LEAN_AND_MEAN
#include <windows.h>

class IIPCDriver
{
public:
	virtual ~IIPCDriver() = default;
	virtual void SetDeviceTransform(const protocol::SetDeviceTransform &newTransform) = 0;
	virtual void HandleApplyRandomOffset() = 0;
	virtual void HandleSetAlignmentSpeedParams(const protocol::AlignmentSpeedParams params) = 0;
};

class IPCServer
{
public:
	IPCServer(IIPCDriver *driver, std::string pipeName = OPENVR_SPACECALIBRATOR_PIPE_NAME) : driver(driver), pipeName(std::move(pipeName)) { }
	~IPCServer();

	void Run();
	void Stop();

private:
	void HandleRequest(const protocol::Request &request, protocol::Response &response);

	struct PipeInstance
	{
		OVERLAPPED overlap; // Used by the API
		HANDLE pipe;
		IPCServer *server;

		protocol::Request request;
		protocol::Response response;
	};

	PipeInstance *CreatePipeInstance(HANDLE pipe);
	void ClosePipeInstance(PipeInstance *pipeInst);

	static void RunThread(IPCServer *_this);
	static BOOL CreateAndConnectInstance(LPOVERLAPPED overlap, HANDLE &pipe, const std::string &pipeName);
	static void WINAPI CompletedReadCallback(DWORD err, DWORD bytesRead, LPOVERLAPPED overlap);
	static void WINAPI CompletedWriteCallback(DWORD err, DWORD bytesWritten, LPOVERLAPPED overlap);

	std::thread mainThread;

	std::atomic_bool running{ false };
	std::atomic_bool stop{ false };

	std::set<PipeInstance *> pipes;
	HANDLE connectEvent;

	IIPCDriver *driver;
	std::string pipeName;
};
