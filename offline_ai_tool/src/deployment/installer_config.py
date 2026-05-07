#!/usr/bin/env python3
"""
Installer Configuration for Offline AI Tool

This module handles:
- Cross-platform installer creation
- Configuration migration tools
- Uninstall procedures
- Update notification system
"""

import os
import sys
import json
import shutil
import winreg
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from enum import Enum
import logging
import platform
import subprocess


class InstallerType(Enum):
    """Installer types."""
    PORTABLE = "portable"
    SYSTEM_WIDE = "system_wide"
    USER_LOCAL = "user_local"


class Platform(Enum):
    """Target platforms."""
    WINDOWS = "windows"
    MACOS = "macos"
    LINUX = "linux"


@dataclass
class InstallerConfig:
    """Installer configuration."""
    app_name: str = "Offline AI Tool"
    app_version: str = "1.0.0"
    app_description: str = "Offline AI Tool for Dictation & Document Processing"
    app_publisher: str = "Offline AI Team"
    app_url: str = "https://github.com/offline-ai-tool"
    
    # Installation paths
    install_dir: Optional[str] = None
    data_dir: Optional[str] = None
    config_dir: Optional[str] = None
    
    # Features
    create_desktop_shortcut: bool = True
    create_start_menu: bool = True
    add_to_path: bool = False
    auto_start: bool = False
    
    # Files and directories
    executable_name: str = "OfflineAITool"
    icon_file: Optional[str] = None
    license_file: Optional[str] = None
    
    # Uninstaller
    create_uninstaller: bool = True
    uninstaller_name: str = "uninstall"


class InstallerCreator:
    """Cross-platform installer creator."""
    
    def __init__(self, config: InstallerConfig):
        """Initialize installer creator."""
        self.config = config
        self.platform = self._detect_platform()
        self.logger = logging.getLogger(__name__)
        
    def _detect_platform(self) -> Platform:
        """Detect current platform."""
        system = platform.system().lower()
        if system == "windows":
            return Platform.WINDOWS
        elif system == "darwin":
            return Platform.MACOS
        else:
            return Platform.LINUX
            
    def create_installer(self, source_dir: Path, output_dir: Path) -> Path:
        """Create installer for current platform."""
        if self.platform == Platform.WINDOWS:
            return self._create_windows_installer(source_dir, output_dir)
        elif self.platform == Platform.MACOS:
            return self._create_macos_installer(source_dir, output_dir)
        else:
            return self._create_linux_installer(source_dir, output_dir)
            
    def _create_windows_installer(self, source_dir: Path, output_dir: Path) -> Path:
        """Create Windows installer using Inno Setup script."""
        # Create Inno Setup script
        iss_content = self._generate_inno_setup_script(source_dir)
        
        iss_file = output_dir / f"{self.config.app_name.replace(' ', '')}.iss"
        iss_file.write_text(iss_content, encoding='utf-8')
        
        # For now, return the ISS file path
        # In a real implementation, you would call Inno Setup compiler
        return iss_file
        
    def _generate_inno_setup_script(self, source_dir: Path) -> str:
        """Generate Inno Setup script content."""
        app_name = self.config.app_name
        app_version = self.config.app_version
        app_publisher = self.config.app_publisher
        app_url = self.config.app_url
        executable = f"{self.config.executable_name}.exe"
        
        install_dir = self.config.install_dir or f"{{autopf}}\\{app_name}"
        
        script = f"""[Setup]
AppId={{{{12345678-1234-5678-9ABC-123456789012}}}}
AppName={app_name}
AppVersion={app_version}
AppPublisher={app_publisher}
AppPublisherURL={app_url}
AppSupportURL={app_url}
AppUpdatesURL={app_url}
DefaultDirName={install_dir}
DefaultGroupName={app_name}
AllowNoIcons=yes
LicenseFile={source_dir / "LICENSE.txt" if (source_dir / "LICENSE.txt").exists() else ""}
OutputDir={source_dir.parent / "installers"}
OutputBaseFilename={app_name.replace(' ', '')}-{app_version}-Setup
SetupIconFile={source_dir / "icon.ico" if (source_dir / "icon.ico").exists() else ""}
Compression=lzma
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{{cm:CreateDesktopIcon}}"; GroupDescription: "{{cm:AdditionalIcons}}"; Flags: unchecked
Name: "quicklaunchicon"; Description: "{{cm:CreateQuickLaunchIcon}}"; GroupDescription: "{{cm:AdditionalIcons}}"; Flags: unchecked; OnlyBelowVersion: 6.1

[Files]
Source: "{source_dir / executable}"; DestDir: "{{app}}"; Flags: ignoreversion
Source: "{source_dir}\\*"; DestDir: "{{app}}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{{group}}\\{app_name}"; Filename: "{{app}}\\{executable}"
Name: "{{group}}\\{{cm:UninstallProgram,{app_name}}}"; Filename: "{{uninstallexe}}"
Name: "{{autodesktop}}\\{app_name}"; Filename: "{{app}}\\{executable}"; Tasks: desktopicon
Name: "{{userappdata}}\\Microsoft\\Internet Explorer\\Quick Launch\\{app_name}"; Filename: "{{app}}\\{executable}"; Tasks: quicklaunchicon

[Run]
Filename: "{{app}}\\{executable}"; Description: "{{cm:LaunchProgram,{app_name}}}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{{app}}"
"""
        return script
        
    def _create_macos_installer(self, source_dir: Path, output_dir: Path) -> Path:
        """Create macOS installer (.pkg)."""
        # Create a simple .app bundle structure
        app_name = f"{self.config.app_name}.app"
        app_bundle = output_dir / app_name
        
        # Create bundle structure
        contents_dir = app_bundle / "Contents"
        macos_dir = contents_dir / "MacOS"
        resources_dir = contents_dir / "Resources"
        
        contents_dir.mkdir(parents=True, exist_ok=True)
        macos_dir.mkdir(exist_ok=True)
        resources_dir.mkdir(exist_ok=True)
        
        # Copy executable
        executable_src = source_dir / self.config.executable_name
        executable_dst = macos_dir / self.config.executable_name
        if executable_src.exists():
            shutil.copy2(executable_src, executable_dst)
            executable_dst.chmod(0o755)
            
        # Create Info.plist
        info_plist = self._generate_macos_info_plist()
        (contents_dir / "Info.plist").write_text(info_plist)
        
        return app_bundle
        
    def _generate_macos_info_plist(self) -> str:
        """Generate macOS Info.plist content."""
        return f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleDevelopmentRegion</key>
    <string>en</string>
    <key>CFBundleExecutable</key>
    <string>{self.config.executable_name}</string>
    <key>CFBundleIdentifier</key>
    <string>com.offlineai.{self.config.executable_name.lower()}</string>
    <key>CFBundleInfoDictionaryVersion</key>
    <string>6.0</string>
    <key>CFBundleName</key>
    <string>{self.config.app_name}</string>
    <key>CFBundlePackageType</key>
    <string>APPL</string>
    <key>CFBundleShortVersionString</key>
    <string>{self.config.app_version}</string>
    <key>CFBundleVersion</key>
    <string>{self.config.app_version}</string>
    <key>LSMinimumSystemVersion</key>
    <string>10.15</string>
    <key>NSHighResolutionCapable</key>
    <true/>
</dict>
</plist>"""
        
    def _create_linux_installer(self, source_dir: Path, output_dir: Path) -> Path:
        """Create Linux installer (.deb or .rpm)."""
        # Create a simple installation script
        install_script = self._generate_linux_install_script(source_dir)
        
        script_path = output_dir / f"install-{self.config.app_name.lower().replace(' ', '-')}.sh"
        script_path.write_text(install_script)
        script_path.chmod(0o755)
        
        return script_path
        
    def _generate_linux_install_script(self, source_dir: Path) -> str:
        """Generate Linux installation script."""
        app_name = self.config.app_name
        executable = self.config.executable_name
        install_dir = self.config.install_dir or f"/opt/{app_name.lower().replace(' ', '-')}"
        
        return f"""#!/bin/bash
# {app_name} Installation Script
# Version: {self.config.app_version}

set -e

APP_NAME="{app_name}"
EXECUTABLE="{executable}"
INSTALL_DIR="{install_dir}"
DESKTOP_FILE="/usr/share/applications/{executable.lower()}.desktop"

echo "Installing $APP_NAME..."

# Check if running as root
if [[ $EUID -ne 0 ]]; then
   echo "This script must be run as root (use sudo)" 
   exit 1
fi

# Create installation directory
mkdir -p "$INSTALL_DIR"

# Copy files
cp -r {source_dir}/* "$INSTALL_DIR/"

# Make executable
chmod +x "$INSTALL_DIR/$EXECUTABLE"

# Create desktop entry
cat > "$DESKTOP_FILE" << EOF
[Desktop Entry]
Version=1.0
Type=Application
Name={app_name}
Comment={self.config.app_description}
Exec=$INSTALL_DIR/$EXECUTABLE
Icon=$INSTALL_DIR/icon.png
Terminal=false
Categories=Office;Utility;
EOF

# Create symlink in /usr/local/bin
ln -sf "$INSTALL_DIR/$EXECUTABLE" "/usr/local/bin/{executable.lower()}"

echo "Installation completed successfully!"
echo "You can now run '{executable.lower()}' from the command line"
echo "or find '{app_name}' in your applications menu."
"""


class ConfigurationMigrator:
    """Configuration migration utility."""
    
    def __init__(self):
        """Initialize configuration migrator."""
        self.logger = logging.getLogger(__name__)
        
    def migrate_config(self, old_version: str, new_version: str, config_dir: Path) -> bool:
        """Migrate configuration from old version to new version."""
        try:
            old_config_file = config_dir / f"settings-{old_version}.json"
            new_config_file = config_dir / f"settings-{new_version}.json"
            
            if not old_config_file.exists():
                self.logger.warning(f"Old configuration file not found: {old_config_file}")
                return False
                
            # Load old configuration
            with open(old_config_file, 'r') as f:
                old_config = json.load(f)
                
            # Migrate configuration (version-specific logic would go here)
            new_config = self._migrate_config_data(old_config, old_version, new_version)
            
            # Save new configuration
            with open(new_config_file, 'w') as f:
                json.dump(new_config, f, indent=2)
                
            self.logger.info(f"Configuration migrated from {old_version} to {new_version}")
            return True
            
        except Exception as e:
            self.logger.error(f"Configuration migration failed: {e}")
            return False
            
    def _migrate_config_data(self, old_config: Dict[str, Any], old_version: str, new_version: str) -> Dict[str, Any]:
        """Migrate configuration data between versions."""
        # This is where version-specific migration logic would go
        new_config = old_config.copy()
        
        # Example migration logic
        if old_version == "0.9.0" and new_version == "1.0.0":
            # Rename old settings
            if "old_setting" in new_config:
                new_config["new_setting"] = new_config.pop("old_setting")
                
            # Add new default settings
            new_config.setdefault("new_feature", {"enabled": True})
            
        # Update version
        new_config["version"] = new_version
        
        return new_config


class UninstallManager:
    """Uninstaller management."""
    
    def __init__(self, config: InstallerConfig):
        """Initialize uninstall manager."""
        self.config = config
        self.platform = self._detect_platform()
        self.logger = logging.getLogger(__name__)
        
    def _detect_platform(self) -> Platform:
        """Detect current platform."""
        system = platform.system().lower()
        if system == "windows":
            return Platform.WINDOWS
        elif system == "darwin":
            return Platform.MACOS
        else:
            return Platform.LINUX
            
    def create_uninstaller(self, install_dir: Path) -> Path:
        """Create uninstaller for current platform."""
        if self.platform == Platform.WINDOWS:
            return self._create_windows_uninstaller(install_dir)
        elif self.platform == Platform.MACOS:
            return self._create_macos_uninstaller(install_dir)
        else:
            return self._create_linux_uninstaller(install_dir)
            
    def _create_windows_uninstaller(self, install_dir: Path) -> Path:
        """Create Windows uninstaller script."""
        uninstall_script = f"""@echo off
echo Uninstalling {self.config.app_name}...

REM Remove installation directory
rmdir /s /q "{install_dir}"

REM Remove desktop shortcut
del "%USERPROFILE%\\Desktop\\{self.config.app_name}.lnk" 2>nul

REM Remove start menu entry
rmdir /s /q "%APPDATA%\\Microsoft\\Windows\\Start Menu\\Programs\\{self.config.app_name}" 2>nul

REM Remove registry entries (if any)
reg delete "HKCU\\Software\\{self.config.app_publisher}\\{self.config.app_name}" /f 2>nul

echo {self.config.app_name} has been uninstalled.
pause
"""
        
        uninstaller_path = install_dir / f"{self.config.uninstaller_name}.bat"
        uninstaller_path.write_text(uninstall_script)
        
        return uninstaller_path
        
    def _create_macos_uninstaller(self, install_dir: Path) -> Path:
        """Create macOS uninstaller script."""
        uninstall_script = f"""#!/bin/bash
echo "Uninstalling {self.config.app_name}..."

# Remove application bundle
rm -rf "/Applications/{self.config.app_name}.app"

# Remove user data (optional)
read -p "Remove user data? (y/N): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    rm -rf "$HOME/Library/Application Support/{self.config.app_name}"
    rm -rf "$HOME/Library/Preferences/com.offlineai.{self.config.executable_name.lower()}.plist"
fi

echo "{self.config.app_name} has been uninstalled."
"""
        
        uninstaller_path = install_dir / f"{self.config.uninstaller_name}.sh"
        uninstaller_path.write_text(uninstall_script)
        uninstaller_path.chmod(0o755)
        
        return uninstaller_path
        
    def _create_linux_uninstaller(self, install_dir: Path) -> Path:
        """Create Linux uninstaller script."""
        uninstall_script = f"""#!/bin/bash
echo "Uninstalling {self.config.app_name}..."

# Check if running as root
if [[ $EUID -ne 0 ]]; then
   echo "This script must be run as root (use sudo)" 
   exit 1
fi

# Remove installation directory
rm -rf "{install_dir}"

# Remove desktop entry
rm -f "/usr/share/applications/{self.config.executable_name.lower()}.desktop"

# Remove symlink
rm -f "/usr/local/bin/{self.config.executable_name.lower()}"

echo "{self.config.app_name} has been uninstalled."
"""
        
        uninstaller_path = install_dir / f"{self.config.uninstaller_name}.sh"
        uninstaller_path.write_text(uninstall_script)
        uninstaller_path.chmod(0o755)
        
        return uninstaller_path


def main():
    """Main installer configuration function."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Installer Configuration Tool")
    parser.add_argument("--source", required=True, help="Source directory")
    parser.add_argument("--output", required=True, help="Output directory")
    parser.add_argument("--version", default="1.0.0", help="Application version")
    parser.add_argument("--type", choices=["installer", "uninstaller"], 
                       default="installer", help="Create installer or uninstaller")
    
    args = parser.parse_args()
    
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    source_dir = Path(args.source)
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Create installer configuration
    config = InstallerConfig(
        app_version=args.version
    )
    
    if args.type == "installer":
        # Create installer
        creator = InstallerCreator(config)
        installer_path = creator.create_installer(source_dir, output_dir)
        print(f"✅ Installer created: {installer_path}")
        
    else:
        # Create uninstaller
        manager = UninstallManager(config)
        uninstaller_path = manager.create_uninstaller(source_dir)
        print(f"✅ Uninstaller created: {uninstaller_path}")


if __name__ == "__main__":
    main()
