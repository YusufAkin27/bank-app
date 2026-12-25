// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/Object.h"
enum class EAttenuationDistanceModel : uint8 { Linear, Logarithmic, Inverse, LogReverse, NaturalSound, Custom }; namespace EAttenuationShape { enum Type : int { Sphere, Capsule, Box, Cone }; }
struct FBaseAttenuationSettings { EAttenuationDistanceModel DistanceAlgorithm; TEnumAsByte<EAttenuationShape::Type> AttenuationShape; float dBAttenuationAtMax; FVector AttenuationShapeExtents; float ConeOffset; float FalloffDistance; };
