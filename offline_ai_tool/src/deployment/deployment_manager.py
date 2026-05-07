#!/usr/bin/env python3
"""
Deployment Manager for Offline AI Tool

This module handles:
- Executable creation with PyInstaller
- Cross-platform deployment
- Model bundling and distribution
- Configuration migration
- Auto-update mechanism
- Production readiness validation
"""

import os
import sys
import json
import shutil
import subprocess
import tempfile
import hashlib
import zipfile
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, asdict
from enum import Enum
import logging
from datetime import datetime
import platform
import requests
import threading
import time

# Version and build info
__version__ = "1.0.0"
__build__ = "2024.01.001"


class DeploymentTarget(Enum):
    """Deployment target platforms."""
    WINDOWS = "windows"
    MACOS = "macos"
    LINUX = "linux"
    ALL = "all"


class DeploymentMode(Enum):
    """Deployment modes."""
    DEVELOPMENT = "development"
    TESTING = "testing"
    PRODUCTION = "production"


class UpdateChannel(Enum):
    """Update channels."""
    STABLE = "stable"
    BETA = "beta"
    ALPHA = "alpha"


@dataclass
class BuildConfig:
    """Build configuration."""
    version: str
    build_number: str
    target_platform: DeploymentTarget
    mode: DeploymentMode
    include_models: bool = True
    bundle_dependencies: bool = True
    create_installer: bool = True
    sign_executable: bool = False
    compress_assets: bool = True
    include_debug: bool = False


@dataclass
class DeploymentResult:
    """Deployment result information."""
    success: bool
    build_path: Optional[Path] = None
    installer_path: Optional[Path] = None
    size_mb: float = 0.0
    build_time: float = 0.0
    errors: List[str] = None
    warnings: List[str] = None
    
    def __post_init__(self):
        if self.errors is None:
            self.errors = []
        if self.warnings is None:
            self.warnings = []


class DeploymentManager:
    """Main deployment manager."""
    
    def __init__(self, project_root: Optional[Path] = None):
        """Initialize deployment manager."""
        self.project_root = project_root or Path(__file__).parent.parent.parent
        self.build_dir = self.project_root / "build"
        self.dist_dir = self.project_root / "dist"
        self.temp_dir = None
        
        # Setup logging
        self.logger = logging.getLogger(__name__)
        
        # Build configuration
        self.config = BuildConfig(
            version=__version__,
            build_number=__build__,
            target_platform=self._detect_platform(),
            mode=DeploymentMode.PRODUCTION
        )
        
        # Callbacks
        self.progress_callback = None
        self.status_callback = None
        
    def _detect_platform(self) -> DeploymentTarget:
        """Detect current platform."""
        system = platform.system().lower()
        if system == "windows":
            return DeploymentTarget.WINDOWS
        elif system == "darwin":
            return DeploymentTarget.MACOS
        elif system == "linux":
            return DeploymentTarget.LINUX
        else:
            return DeploymentTarget.LINUX  # Default fallback
            
    def set_callbacks(self, progress_callback=None, status_callback=None):
        """Set progress and status callbacks."""
        self.progress_callback = progress_callback
        self.status_callback = status_callback
        
    def _update_progress(self, progress: float, message: str = ""):
        """Update progress."""
        if self.progress_callback:
            self.progress_callback(progress, message)
            
    def _update_status(self, status: str):
        """Update status."""
        if self.status_callback:
            self.status_callback(status)
        self.logger.info(status)
        
    def create_executable(self, config: Optional[BuildConfig] = None) -> DeploymentResult:
        """Create executable using PyInstaller."""
        if config:
            self.config = config
            
        start_time = time.time()
        result = DeploymentResult(success=False)
        
        try:
            self._update_status("Starting executable creation...")
            self._update_progress(0.0, "Preparing build environment")
            
            # Prepare build environment
            self._prepare_build_environment()
            self._update_progress(10.0, "Build environment ready")
            
            # Create PyInstaller spec
            spec_file = self._create_pyinstaller_spec()
            self._update_progress(20.0, "PyInstaller spec created")
            
            # Bundle models if requested
            if self.config.include_models:
                self._bundle_models()
                self._update_progress(40.0, "Models bundled")
            
            # Run PyInstaller
            self._update_status("Running PyInstaller...")
            exe_path = self._run_pyinstaller(spec_file)
            self._update_progress(70.0, "Executable created")
            
            # Create installer if requested
            installer_path = None
            if self.config.create_installer:
                installer_path = self._create_installer(exe_path)
                self._update_progress(90.0, "Installer created")
            
            # Calculate build info
            build_time = time.time() - start_time
            size_mb = self._calculate_size(exe_path) / (1024 * 1024)
            
            result = DeploymentResult(
                success=True,
                build_path=exe_path,
                installer_path=installer_path,
                size_mb=size_mb,
                build_time=build_time
            )
            
            self._update_progress(100.0, "Deployment complete")
            self._update_status(f"Deployment successful! Size: {size_mb:.1f}MB, Time: {build_time:.1f}s")
            
        except Exception as e:
            result.errors.append(str(e))
            self.logger.error(f"Deployment failed: {e}")
            self._update_status(f"Deployment failed: {e}")
            
        return result
        
    def _prepare_build_environment(self):
        """Prepare build environment."""
        # Create build directories
        self.build_dir.mkdir(exist_ok=True)
        self.dist_dir.mkdir(exist_ok=True)
        
        # Create temporary directory
        self.temp_dir = Path(tempfile.mkdtemp(prefix="offline_ai_build_"))
        
        # Copy source files
        src_dir = self.project_root / "offline_ai_tool" / "src"
        temp_src = self.temp_dir / "src"
        shutil.copytree(src_dir, temp_src, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
        
    def _create_pyinstaller_spec(self) -> Path:
        """Create PyInstaller spec file."""
        spec_content = f'''# -*- mode: python ; coding: utf-8 -*-

block_cipher = None

a = Analysis(
    ['src/main.py'],
    pathex=['{self.temp_dir}'],
    binaries=[],
    datas=[
        ('src/gui/assets', 'gui/assets'),
        ('src/config/default_settings.yaml', 'config'),
    ],
    hiddenimports=[
        'tkinter',
        'tkinter.ttk',
        'PIL',
        'numpy',
        'scipy',
        'sklearn',
        'transformers',
        'torch',
        'whisper',
        'faiss',
        'requests',
        'yaml',
        'chardet',
    ],
    hookspath=[],
    hooksconfig={{}},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='OfflineAITool',
    debug={str(self.config.include_debug).lower()},
    bootloader_ignore_signals=False,
    strip=False,
    upx={str(self.config.compress_assets).lower()},
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='src/gui/assets/icon.ico' if (Path('src/gui/assets/icon.ico').exists()) else None,
)
'''
        
        spec_file = self.temp_dir / "offline_ai_tool.spec"
        spec_file.write_text(spec_content)
        return spec_file
        
    def _bundle_models(self):
        """Bundle AI models with the application."""
        models_dir = self.project_root / "models"
        if not models_dir.exists():
            return
            
        # Copy essential models
        temp_models = self.temp_dir / "models"
        temp_models.mkdir(exist_ok=True)
        
        # Copy lightweight models only for production
        essential_models = [
            "whisper/tiny.pt",
            "embeddings/all-MiniLM-L6-v2",
            "llm/llama2-7b-chat.gguf"
        ]
        
        for model_path in essential_models:
            src_path = models_dir / model_path
            if src_path.exists():
                dst_path = temp_models / model_path
                dst_path.parent.mkdir(parents=True, exist_ok=True)
                if src_path.is_file():
                    shutil.copy2(src_path, dst_path)
                else:
                    shutil.copytree(src_path, dst_path, ignore=shutil.ignore_patterns('*.tmp'))
                    
    def _run_pyinstaller(self, spec_file: Path) -> Path:
        """Run PyInstaller to create executable."""
        cmd = [
            sys.executable, "-m", "PyInstaller",
            "--clean",
            "--noconfirm",
            f"--distpath={self.dist_dir}",
            f"--workpath={self.build_dir}",
            str(spec_file)
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True, cwd=self.temp_dir)
        
        if result.returncode != 0:
            raise RuntimeError(f"PyInstaller failed: {result.stderr}")
            
        # Find the created executable
        exe_name = "OfflineAITool.exe" if self.config.target_platform == DeploymentTarget.WINDOWS else "OfflineAITool"
        exe_path = self.dist_dir / exe_name
        
        if not exe_path.exists():
            raise RuntimeError(f"Executable not found at {exe_path}")
            
        return exe_path
        
    def _create_installer(self, exe_path: Path) -> Optional[Path]:
        """Create installer package."""
        if self.config.target_platform == DeploymentTarget.WINDOWS:
            return self._create_windows_installer(exe_path)
        elif self.config.target_platform == DeploymentTarget.MACOS:
            return self._create_macos_installer(exe_path)
        else:
            return self._create_linux_installer(exe_path)
            
    def _create_windows_installer(self, exe_path: Path) -> Path:
        """Create Windows installer using NSIS or Inno Setup."""
        # For now, create a simple ZIP package
        installer_path = self.dist_dir / f"OfflineAITool-{self.config.version}-Windows.zip"
        
        with zipfile.ZipFile(installer_path, 'w', zipfile.ZIP_DEFLATED) as zf:
            zf.write(exe_path, exe_path.name)
            
            # Add documentation
            docs_dir = self.project_root / "docs"
            if docs_dir.exists():
                for doc_file in docs_dir.glob("*.md"):
                    zf.write(doc_file, f"docs/{doc_file.name}")
                    
        return installer_path
        
    def _create_macos_installer(self, exe_path: Path) -> Path:
        """Create macOS installer (.dmg)."""
        # For now, create a ZIP package
        installer_path = self.dist_dir / f"OfflineAITool-{self.config.version}-macOS.zip"
        
        with zipfile.ZipFile(installer_path, 'w', zipfile.ZIP_DEFLATED) as zf:
            zf.write(exe_path, exe_path.name)
            
        return installer_path
        
    def _create_linux_installer(self, exe_path: Path) -> Path:
        """Create Linux installer (.tar.gz)."""
        import tarfile
        
        installer_path = self.dist_dir / f"OfflineAITool-{self.config.version}-Linux.tar.gz"
        
        with tarfile.open(installer_path, 'w:gz') as tf:
            tf.add(exe_path, exe_path.name)
            
        return installer_path
        
    def _calculate_size(self, path: Path) -> int:
        """Calculate total size of file or directory."""
        if path.is_file():
            return path.stat().st_size
        else:
            total = 0
            for item in path.rglob('*'):
                if item.is_file():
                    total += item.stat().st_size
            return total
            
    def cleanup(self):
        """Clean up temporary files."""
        if self.temp_dir and self.temp_dir.exists():
            shutil.rmtree(self.temp_dir, ignore_errors=True)


class AutoUpdater:
    """Auto-update mechanism."""
    
    def __init__(self, current_version: str, update_url: str, channel: UpdateChannel = UpdateChannel.STABLE):
        """Initialize auto-updater."""
        self.current_version = current_version
        self.update_url = update_url
        self.channel = channel
        self.logger = logging.getLogger(__name__)
        
    def check_for_updates(self) -> Optional[Dict[str, Any]]:
        """Check for available updates."""
        try:
            response = requests.get(f"{self.update_url}/version/{self.channel.value}", timeout=10)
            response.raise_for_status()
            
            update_info = response.json()
            
            if self._is_newer_version(update_info.get('version', '')):
                return update_info
                
        except Exception as e:
            self.logger.error(f"Failed to check for updates: {e}")
            
        return None
        
    def _is_newer_version(self, remote_version: str) -> bool:
        """Check if remote version is newer than current."""
        try:
            current_parts = [int(x) for x in self.current_version.split('.')]
            remote_parts = [int(x) for x in remote_version.split('.')]
            
            # Pad shorter version with zeros
            max_len = max(len(current_parts), len(remote_parts))
            current_parts.extend([0] * (max_len - len(current_parts)))
            remote_parts.extend([0] * (max_len - len(remote_parts)))
            
            return remote_parts > current_parts
            
        except ValueError:
            return False
            
    def download_update(self, update_info: Dict[str, Any], download_path: Path) -> bool:
        """Download update package."""
        try:
            download_url = update_info.get('download_url')
            if not download_url:
                return False
                
            response = requests.get(download_url, stream=True, timeout=30)
            response.raise_for_status()
            
            total_size = int(response.headers.get('content-length', 0))
            downloaded = 0
            
            with open(download_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)
                        
            # Verify checksum if provided
            expected_checksum = update_info.get('checksum')
            if expected_checksum:
                actual_checksum = self._calculate_checksum(download_path)
                if actual_checksum != expected_checksum:
                    download_path.unlink()
                    return False
                    
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to download update: {e}")
            return False
            
    def _calculate_checksum(self, file_path: Path) -> str:
        """Calculate SHA256 checksum of file."""
        sha256_hash = hashlib.sha256()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                sha256_hash.update(chunk)
        return sha256_hash.hexdigest()


def main():
    """Main deployment function."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Offline AI Tool Deployment Manager")
    parser.add_argument("--version", default=__version__, help="Version number")
    parser.add_argument("--target", choices=["windows", "macos", "linux", "all"], 
                       default="auto", help="Target platform")
    parser.add_argument("--mode", choices=["development", "testing", "production"],
                       default="production", help="Deployment mode")
    parser.add_argument("--no-models", action="store_true", help="Don't bundle models")
    parser.add_argument("--no-installer", action="store_true", help="Don't create installer")
    parser.add_argument("--debug", action="store_true", help="Include debug info")
    
    args = parser.parse_args()
    
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Create deployment manager
    manager = DeploymentManager()
    
    # Configure build
    config = BuildConfig(
        version=args.version,
        build_number=datetime.now().strftime("%Y.%m.%d"),
        target_platform=DeploymentTarget(args.target) if args.target != "auto" else manager._detect_platform(),
        mode=DeploymentMode(args.mode),
        include_models=not args.no_models,
        create_installer=not args.no_installer,
        include_debug=args.debug
    )
    
    # Set callbacks
    def progress_callback(progress: float, message: str):
        print(f"Progress: {progress:.1f}% - {message}")
        
    def status_callback(status: str):
        print(f"Status: {status}")
        
    manager.set_callbacks(progress_callback, status_callback)
    
    try:
        # Create executable
        result = manager.create_executable(config)
        
        if result.success:
            print(f"\n✅ Deployment successful!")
            print(f"📦 Executable: {result.build_path}")
            if result.installer_path:
                print(f"💿 Installer: {result.installer_path}")
            print(f"📏 Size: {result.size_mb:.1f} MB")
            print(f"⏱️  Build time: {result.build_time:.1f} seconds")
        else:
            print(f"\n❌ Deployment failed!")
            for error in result.errors:
                print(f"   Error: {error}")
                
    finally:
        manager.cleanup()


if __name__ == "__main__":
    main()
