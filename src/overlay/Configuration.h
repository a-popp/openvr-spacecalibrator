#pragma once

#include "Calibration.h"

#include <istream>
#include <ostream>

void ParseProfile(CalibrationContext &ctx, std::istream &stream);
void WriteProfile(CalibrationContext &ctx, std::ostream &out);
void LoadProfile(CalibrationContext &ctx);
void SaveProfile(CalibrationContext &ctx);
