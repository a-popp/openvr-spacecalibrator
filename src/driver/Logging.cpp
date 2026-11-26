#define _CRT_SECURE_NO_DEPRECATE
#include "Logging.h"
#include <chrono>

FILE *LogFile = stderr;

void OpenLogFile()
{
	LogFile = fopen("space_calibrator_driver.log", "a");
	if (LogFile == nullptr)
	{
		LogFile = stderr;
	}
}

tm TimeForLog()
{
	auto now = std::chrono::system_clock::now();
	auto nowTime = std::chrono::system_clock::to_time_t(now);
	tm value{};
	localtime_s(&value, &nowTime);
	return value;
}

void LogFlush()
{
	fflush(LogFile);
}