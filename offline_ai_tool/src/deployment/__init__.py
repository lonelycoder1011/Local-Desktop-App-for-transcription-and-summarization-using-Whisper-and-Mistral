"""
Deployment Module for Offline AI Tool

This module provides comprehensive deployment capabilities including:
- Executable creation with PyInstaller
- Production readiness validation
- Cross-platform installer generation
- Auto-update mechanisms
- Configuration migration tools
"""

from .deployment_manager import (
    DeploymentManager,
    AutoUpdater,
    DeploymentTarget,
    DeploymentMode,
    UpdateChannel,
    BuildConfig,
    DeploymentResult
)

from .production_validator import (
    ProductionValidator,
    ValidationLevel,
    ValidationStatus,
    ValidationResult,
    ValidationReport
)

from .installer_config import (
    InstallerCreator,
    InstallerConfig,
    ConfigurationMigrator,
    UninstallManager,
    InstallerType,
    Platform
)

__version__ = "1.0.0"
__all__ = [
    # Deployment Manager
    "DeploymentManager",
    "AutoUpdater",
    "DeploymentTarget",
    "DeploymentMode",
    "UpdateChannel", 
    "BuildConfig",
    "DeploymentResult",
    
    # Production Validator
    "ProductionValidator",
    "ValidationLevel",
    "ValidationStatus",
    "ValidationResult",
    "ValidationReport",
    
    # Installer Configuration
    "InstallerCreator",
    "InstallerConfig",
    "ConfigurationMigrator",
    "UninstallManager",
    "InstallerType",
    "Platform"
]
