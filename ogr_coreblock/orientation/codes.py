# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Why a case of a batch has no result (spec 002, RF-7, RF-12, RF-14, RF-15, RF-21).

The core has no interface texts (AGENTS.md, rule 2): it gives these codes and the interface
translates them. A code names the datum that failed; its position in the ``code`` array of a
result is the index of the case in the batch. When several data of a case fail, the code is the
one of the first in the order of the arguments.

The values are public interface: they are only ever appended, never renumbered.
"""

from __future__ import annotations

from enum import IntEnum


class Code(IntEnum):
    """The code of a case: ``OK`` (0) when it has a result."""

    OK = 0
    #: a dip that is NaN or infinite
    DIP_NOT_FINITE = 1
    #: a dip outside [0°, 90°] (a negative dip is not read as the opposite plane)
    DIP_OUT_OF_RANGE = 2
    DIP_DIRECTION_NOT_FINITE = 3
    STRIKE_NOT_FINITE = 4
    TREND_NOT_FINITE = 5
    PLUNGE_NOT_FINITE = 6
    #: a plunge outside [−90°, 90°]
    PLUNGE_OUT_OF_RANGE = 7
    #: any other azimuth (an apparent-dip direction, the azimuths of a difference)
    AZIMUTH_NOT_FINITE = 8
    DECLINATION_NOT_FINITE = 9
    VECTOR_NOT_FINITE = 10
    #: a vector of length zero where a direction is needed
    VECTOR_ZERO = 11
    POINT_NOT_FINITE = 12
    #: the constant d of a plane n · x = d
    DISTANCE_NOT_FINITE = 13
    TENSOR_NOT_FINITE = 14
    #: a matrix of local axes with a NaN or infinite component
    AXES_NOT_FINITE = 15
    #: two planes parallel within the angular tolerance: no line of intersection (RF-14)
    PARALLEL = 16
    #: three planes with no single common point within the tolerance (RF-15)
    NO_UNIQUE_POINT = 17
    #: a point on the plane, so the normal cannot be turned towards it (RF-21)
    POINT_ON_PLANE = 18
    #: a vertical plane looked at along its strike (RF-12)
    APPARENT_DIP_UNDEFINED = 19

    # spec 003: the stereonet
    #: the semi-angle of a cone is NaN or infinite
    SEMI_ANGLE_NOT_FINITE = 20
    #: the semi-angle of a cone is outside [0°, 180°]
    SEMI_ANGLE_OUT_OF_RANGE = 21
    FRICTION_ANGLE_NOT_FINITE = 22
    #: a friction angle outside [0°, 90°] (in spec 005, outside [0°, 90°): tan 90° is infinite)
    FRICTION_ANGLE_OUT_OF_RANGE = 23
    #: a point of an equal-area net farther than √2 from the centre: no line projects there
    BEYOND_PROJECTION = 24

    # spec 004: blocks
    #: no point satisfies all the half-spaces of a block (RF-16)
    EMPTY_BLOCK = 25
    #: the half-spaces leave a plane, a line or a point: a block of no volume (RF-16)
    FLAT_BLOCK = 26
    #: the half-spaces do not bound a block: it goes on to infinity in some direction (RF-17)
    UNBOUNDED_BLOCK = 27
    #: the joint pyramid of a code is only its apex: a tapered block, finite but not removable (RF-13)
    EMPTY_JOINT_PYRAMID = 28
    #: the joint pyramid of a code meets the excavation pyramid: the block is infinite (RF-13)
    INFINITE_BLOCK = 29
    #: a half-space code outside [0, 2ⁿ), or a digit that is neither 0 nor 1 (RF-11)
    BLOCK_CODE_OUT_OF_RANGE = 30
    #: a length that is NaN or infinite: the edges of a block that has none (RF-6)
    LENGTH_NOT_FINITE = 31

    # spec 005: the strength of joints. "Invalid" is NaN, infinite or outside the range of the
    # parameter in ogr_coreblock.strength.MODELS.
    #: a strength model that is not one of StrengthModel (RF-18)
    STRENGTH_MODEL_UNKNOWN = 32
    #: the cohesion c of Mohr-Coulomb or of the power curve
    COHESION_INVALID = 33
    #: the tensile strength σt of Mohr-Coulomb
    TENSILE_STRENGTH_INVALID = 34
    JRC_INVALID = 35
    #: a JCS that is not positive
    JCS_INVALID = 36
    #: the residual friction angle φr of Barton-Bandis, outside [0°, 90°)
    RESIDUAL_FRICTION_ANGLE_INVALID = 37
    POWER_A_INVALID = 38
    #: the exponent b of the power curve, which must be positive
    POWER_B_INVALID = 39
    #: the parameter d (tensile strength) of the power curve
    POWER_D_INVALID = 40
    #: a waviness angle outside [0°, 90°)
    WAVINESS_INVALID = 41
    NORMAL_STRESS_NOT_FINITE = 42
    NORMAL_FORCE_NOT_FINITE = 43
    #: an area that is NaN, infinite or negative
    AREA_INVALID = 44
    #: a maximum angle of Barton-Bandis outside (0°, 90°)
    MAX_ANGLE_INVALID = 45
    #: a range of normal stresses that is not finite or goes backwards
    STRESS_RANGE_INVALID = 46

    # spec 006: the equilibrium of a rigid block
    #: a weight that is NaN, infinite or negative
    WEIGHT_INVALID = 47
    #: an active or passive force with a NaN or infinite component
    FORCE_NOT_FINITE = 48
    #: a seismic coefficient that is NaN, infinite or negative
    SEISMIC_COEFFICIENT_INVALID = 49
    #: the area times normal of an exposed face with a NaN or infinite component
    EXPOSED_FACE_NOT_FINITE = 50
    #: a design factor of safety that is not a finite positive number
    DESIGN_FS_INVALID = 51
    #: no support pressure reaches the design factor of safety (RF-18): a reason, not bad data
    PRESSURE_UNREACHABLE = 52
    #: no exposed face was given, so no support pressure was computed: a reason, not bad data
    PRESSURE_NOT_REQUESTED = 53
    #: a failure mode that is not one of FailureMode, or its faces out of range (RF-19)
    FAILURE_MODE_UNKNOWN = 54

    # spec 007: water pressures on a face
    #: a polygon with an infinite or partly NaN coordinate, or padding (all NaN) before a vertex
    POLYGON_NOT_FINITE = 55
    #: a vertex of a polygon farther from its plane than 1e-6 of its diameter (RF-17)
    POLYGON_NOT_PLANAR = 56
    #: a polygon whose edges do not all turn the same way, or that winds more than once (RF-17)
    POLYGON_NOT_CONVEX = 57
    #: a water pressure that is NaN or infinite, at a vertex or where a function was asked
    PRESSURE_NOT_FINITE = 58
    #: a factor Hu that is NaN, infinite or outside [0, 1] (RF-12)
    HU_INVALID = 59
    #: a unit weight of water that is not a finite positive number (RF-12)
    UNIT_WEIGHT_INVALID = 60
    #: the elevation of a water level or of a water surface that is NaN or infinite (RF-12)
    WATER_ELEVATION_NOT_FINITE = 61
    #: points that do not define a plane: a linear pressure through them is not unique (RF-5)
    POINTS_COLLINEAR = 62
    #: pressures at points of a plane that no linear pressure takes (RF-5)
    PRESSURE_NOT_LINEAR = 63
    #: an outward normal in the plane of its polygon: it does not say which side is outside (RF-6)
    OUTWARD_IN_PLANE = 64

    # spec 008: support (bolts, shotcrete and pressure)
    #: a bolt type that is not one of BoltType (RF-21)
    BOLT_TYPE_UNKNOWN = 65
    #: a parameter its bolt type uses that is NaN, infinite (only the bonded length may be) or negative
    BOLT_PARAMETER_INVALID = 66
    #: a user-defined table with fewer than two points, distances that do not grow, or a capacity that
    #: is NaN, infinite or negative (RF-21)
    BOLT_TABLE_INVALID = 67
    #: a bolt length that is not positive, lengths inside or anchored that are negative or add up to
    #: more than it, or a distance of a diagram outside it (RF-21)
    BOLT_LENGTH_INVALID = 68
    #: an efficiency method that is not one of EfficiencyMethod (RF-21)
    EFFICIENCY_METHOD_UNKNOWN = 69
    #: a bolt that does not touch its block: a reason, not bad data (RF-2)
    BOLT_MISSES_BLOCK = 70
    #: a bolt that starts inside its block or enters it by a face that is not free: a reason (RF-2)
    BOLT_NOT_FROM_FREE_FACE = 71
    #: a bolt that ends inside its block, with no anchored length: a reason (RF-2)
    BOLT_ENDS_INSIDE = 72
    #: a bolt that leaves its block by a face that is not a joint: a reason (RF-2)
    BOLT_NOT_THROUGH_JOINT = 73
    #: a thickness, shear strength or unit weight of shotcrete that is NaN, infinite or negative (RF-22)
    SHOTCRETE_INVALID = 74
    #: a support pressure that is NaN, infinite or negative (RF-22)
    SUPPORT_PRESSURE_INVALID = 75
    #: a kind of half-space that is not one of FaceKind
    FACE_KIND_UNKNOWN = 76
    #: the length of an edge between two faces that is NaN, infinite or negative
    EDGE_LENGTH_INVALID = 77

    # spec 009: design standards and partial factors
    #: a partial factor that is NaN, infinite or not positive (the favourable variable one may be 0)
    FACTOR_INVALID = 78
    #: an action of a load that is not one of LoadAction (RF-19)
    LOAD_ACTION_UNKNOWN = 79
    #: an effect of a load that is not one of LoadEffect (RF-19)
    LOAD_EFFECT_UNKNOWN = 80
    #: a divisor of the strength of a face that is NaN, infinite or not positive (RF-18)
    STRENGTH_FACTOR_INVALID = 81

    # spec 010: distributions, sampling and probabilistic results
    #: a kind of distribution that is not one of Distribution (RF-6)
    DISTRIBUTION_UNKNOWN = 82
    #: a parameter its distribution uses that is NaN or infinite (RF-6)
    DISTRIBUTION_PARAMETER_NOT_FINITE = 83
    #: a relative minimum or maximum that is negative (RF-6)
    RELATIVE_LIMIT_NEGATIVE = 84
    #: a standard deviation that is not positive, in a distribution that uses it (RF-6)
    STANDARD_DEVIATION_INVALID = 85
    #: a mean that is not positive, in an exponential, lognormal or gamma distribution (RF-6)
    MEAN_NOT_POSITIVE = 86
    #: a triangular distribution whose mode 3·mean − minimum − maximum is outside its limits (RF-6)
    TRIANGULAR_MODE_OUTSIDE = 87
    #: a beta distribution with its mean on a limit or a variance its limits cannot hold (RF-6)
    BETA_MOMENTS_INVALID = 88
    #: limits that leave no probability of the distribution between them (RF-6)
    TRUNCATION_EMPTY = 89
    #: a probability (a uniform number) that is NaN or outside [0, 1]
    PROBABILITY_INVALID = 90
    #: a Fisher K or angular deviation that is not a finite positive number (RF-8)
    FISHER_DISPERSION_INVALID = 91
    #: a percentile that is NaN or outside [0, 100] (RF-18)
    PERCENTILE_INVALID = 92
    #: limits of a histogram that are infinite, not increasing or too close to cut into its intervals (RF-18)
    HISTOGRAM_RANGE_INVALID = 93
    #: no valid finite value to compute with (RF-19, RF-21)
    NOT_ENOUGH_VALUES = 94

    # spec 011: importing joints and the statistics of a set
    #: a row whose orientation value is missing or is not a finite number (RF-6)
    ORIENTATION_NOT_NUMERIC = 95
    #: a quantity that is not a finite number ≥ 0 (RF-6, RF-9)
    QUANTITY_INVALID = 96
    #: a row whose traverse is not defined in the file (RF-6)
    TRAVERSE_UNKNOWN = 97
    #: a row of an oriented-core, curved-borehole or clinorule traverse: not imported (RF-14)
    TRAVERSE_NOT_IMPORTED = 98
    #: a row of a traverse whose data format is not one that is read (RF-6)
    DATA_FORMAT_UNKNOWN = 99
    #: a notice, not an error: an orientation outside its range, read as the plane its normal
    #: defines (RF-2)
    ORIENTATION_NORMALIZED = 100
    #: a notice, not an error: a set number that is not an integer ≥ 1, so the pole has no set (RF-3)
    SET_ID_INVALID = 101
    #: a kind of traverse that is not one of TraverseKind (RF-10)
    TRAVERSE_KIND_UNKNOWN = 102
    #: a minimum bias angle that is not in (0°, 90°] (RF-10)
    BIAS_ANGLE_INVALID = 103
    #: a Terzaghi weight that is not a finite positive number (RF-9)
    TERZAGHI_WEIGHT_INVALID = 104

    # spec 013: scaling blocks
    #: a centre of scaling outside a half-space that moves (RF-3)
    SCALE_CENTRE_OUTSIDE = 105
    #: a factor of scaling that is not in (0, 1] (RF-3)
    SCALE_FACTOR_INVALID = 106
    #: a limit of scaling that is not a positive finite number (RF-8)
    SCALE_LIMIT_INVALID = 107

    # spec 010, change of 2026-12-13: the best fit
    #: values for which no candidate of the best fit can be defined: a range that overflows (RF-19)
    FIT_UNDEFINED = 108

    # spec 011, change of 2026-12-24: the results file of the stereonet program
    #: a notice, not an error: a pole names its set and several sets have that name, so it has none (RF-16)
    SET_NAME_AMBIGUOUS = 109
