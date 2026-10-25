# -*- coding: utf-8 -*-
"""
ByteDance / Douyin Device Fingerprints & Hardware Management Package (v40.5.0)
=============================================================================
Exports:
- DEVICE_TEMPLATES, APP_CONFIGS
- generate_hardware_profile, list_available_models
- DeviceRegistrar
"""

from .hardware_templates import APP_CONFIGS, DEVICE_TEMPLATES
from .profile_generator import generate_hardware_profile, list_available_models
from .device_registrar import DeviceRegistrar

__all__ = [
    "DEVICE_TEMPLATES",
    "APP_CONFIGS",
    "generate_hardware_profile",
    "list_available_models",
    "DeviceRegistrar",
]
