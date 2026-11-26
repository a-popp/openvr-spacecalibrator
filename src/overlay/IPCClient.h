#pragma once

#include "Protocol.h"

#include <string>
#include <utility>

class IPCClient
{
public:
	IPCClient(std::string pipeName = OPENVR_SPACECALIBRATOR_PIPE_NAME) : pipeName(std::move(pipeName)) { }
	~IPCClient();

	void Connect();
	protocol::Response SendBlocking(const protocol::Request &request);

	void Send(const protocol::Request &request);
	protocol::Response Receive();

private:
	HANDLE pipe = INVALID_HANDLE_VALUE;
	std::string pipeName;
};