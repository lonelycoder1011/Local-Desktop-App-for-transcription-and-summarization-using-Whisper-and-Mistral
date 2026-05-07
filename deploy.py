#!/usr/bin/env python3
"""
Complete Deployment Script for Offline AI Tool

This script handles the complete deployment process:
- Production readiness validation
- Executable creation
- Installer generation
- Final system testing
"""

import os
import sys
import json
import time
import logging
from pathlib import Path
from typing import Optional
import argparse

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root / "offline_ai_tool" / "src"))

try:
    from deployment.deployment_manager import DeploymentManager, BuildConfig, DeploymentTarget, DeploymentMode
    from deployment.production_validator import ProductionValidator, ValidationLevel
    from deployment.installer_config import InstallerCreator, InstallerConfig, UninstallManager
except ImportError as e:
    print(f"❌ Import error: {e}")
    print("Please ensure all deployment modules are available")
    sys.exit(1)


class CompleteDeploymentManager:
    """Complete deployment management system."""
    
    def __init__(self, project_root: Path):
        """Initialize complete deployment manager."""
        self.project_root = project_root
        self.logger = self._setup_logging()
        
        # Initialize components
        self.validator = ProductionValidator(project_root)
        self.deployment_manager = DeploymentManager(project_root)
        
        # Results storage
        self.validation_report = None
        self.deployment_result = None
        self.installer_path = None
        
    def _setup_logging(self) -> logging.Logger:
        """Setup logging configuration."""
        log_dir = self.project_root / "logs"
        log_dir.mkdir(exist_ok=True)
        
        log_file = log_dir / f"deployment_{int(time.time())}.log"
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler(sys.stdout)
            ]
        )
        
        return logging.getLogger(__name__)
        
    def deploy_complete_system(self, 
                             version: str = "1.0.0",
                             validation_level: ValidationLevel = ValidationLevel.STANDARD,
                             target_platform: Optional[DeploymentTarget] = None,
                             skip_validation: bool = False,
                             skip_installer: bool = False) -> bool:
        """Deploy the complete system."""
        
        self.logger.info("🚀 Starting complete system deployment")
        self.logger.info(f"Version: {version}")
        self.logger.info(f"Validation Level: {validation_level.value}")
        
        try:
            # Step 1: Production Readiness Validation
            if not skip_validation:
                self.logger.info("📋 Step 1: Production Readiness Validation")
                if not self._run_validation(validation_level, version):
                    self.logger.error("❌ Validation failed - deployment aborted")
                    return False
                self.logger.info("✅ Validation completed successfully")
            else:
                self.logger.info("⏭️  Skipping validation as requested")
                
            # Step 2: Create Executable
            self.logger.info("🔨 Step 2: Creating Executable")
            if not self._create_executable(version, target_platform):
                self.logger.error("❌ Executable creation failed")
                return False
            self.logger.info("✅ Executable created successfully")
            
            # Step 3: Create Installer
            if not skip_installer:
                self.logger.info("📦 Step 3: Creating Installer")
                if not self._create_installer(version):
                    self.logger.error("❌ Installer creation failed")
                    return False
                self.logger.info("✅ Installer created successfully")
            else:
                self.logger.info("⏭️  Skipping installer creation as requested")
                
            # Step 4: Final Validation
            self.logger.info("🔍 Step 4: Final System Testing")
            if not self._run_final_tests():
                self.logger.error("⚠️  Final tests completed with warnings")
            else:
                self.logger.info("✅ Final tests completed successfully")
                
            # Step 5: Generate Deployment Report
            self.logger.info("📊 Step 5: Generating Deployment Report")
            self._generate_deployment_report(version)
            
            self.logger.info("🎉 Complete system deployment finished successfully!")
            return True
            
        except Exception as e:
            self.logger.error(f"❌ Deployment failed with exception: {e}")
            return False
            
    def _run_validation(self, level: ValidationLevel, version: str) -> bool:
        """Run production readiness validation."""
        try:
            def progress_callback(progress: float, message: str):
                self.logger.info(f"Validation Progress: {progress:.1f}% - {message}")
                
            def status_callback(status: str):
                self.logger.info(f"Validation Status: {status}")
                
            self.validator.set_callbacks(progress_callback, status_callback)
            
            # Run validation
            self.validation_report = self.validator.validate(level, version)
            
            # Save validation report
            report_path = self.project_root / "validation_report.json"
            self.validator.save_report(self.validation_report, report_path)
            
            # Check if validation passed
            if self.validation_report.failed_tests > 0:
                self.logger.error(f"Validation failed: {self.validation_report.failed_tests} tests failed")
                return False
                
            if self.validation_report.overall_score < 70:
                self.logger.error(f"Validation score too low: {self.validation_report.overall_score:.1f}/100")
                return False
                
            return True
            
        except Exception as e:
            self.logger.error(f"Validation error: {e}")
            return False
            
    def _create_executable(self, version: str, target_platform: Optional[DeploymentTarget]) -> bool:
        """Create executable."""
        try:
            # Configure build
            config = BuildConfig(
                version=version,
                build_number=f"{int(time.time())}",
                target_platform=target_platform or self.deployment_manager._detect_platform(),
                mode=DeploymentMode.PRODUCTION,
                include_models=True,
                create_installer=False,  # We'll create installer separately
                compress_assets=True
            )
            
            def progress_callback(progress: float, message: str):
                self.logger.info(f"Build Progress: {progress:.1f}% - {message}")
                
            def status_callback(status: str):
                self.logger.info(f"Build Status: {status}")
                
            self.deployment_manager.set_callbacks(progress_callback, status_callback)
            
            # Create executable
            self.deployment_result = self.deployment_manager.create_executable(config)
            
            if not self.deployment_result.success:
                self.logger.error("Executable creation failed")
                for error in self.deployment_result.errors:
                    self.logger.error(f"  Error: {error}")
                return False
                
            self.logger.info(f"Executable created: {self.deployment_result.build_path}")
            self.logger.info(f"Size: {self.deployment_result.size_mb:.1f} MB")
            self.logger.info(f"Build time: {self.deployment_result.build_time:.1f} seconds")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Executable creation error: {e}")
            return False
            
    def _create_installer(self, version: str) -> bool:
        """Create installer."""
        try:
            if not self.deployment_result or not self.deployment_result.build_path:
                self.logger.error("No executable available for installer creation")
                return False
                
            # Configure installer
            installer_config = InstallerConfig(
                app_version=version,
                create_desktop_shortcut=True,
                create_start_menu=True,
                create_uninstaller=True
            )
            
            # Create installer
            creator = InstallerCreator(installer_config)
            
            source_dir = self.deployment_result.build_path.parent
            output_dir = self.project_root / "installers"
            output_dir.mkdir(exist_ok=True)
            
            self.installer_path = creator.create_installer(source_dir, output_dir)
            
            self.logger.info(f"Installer created: {self.installer_path}")
            
            # Also create uninstaller
            uninstall_manager = UninstallManager(installer_config)
            uninstaller_path = uninstall_manager.create_uninstaller(source_dir)
            self.logger.info(f"Uninstaller created: {uninstaller_path}")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Installer creation error: {e}")
            return False
            
    def _run_final_tests(self) -> bool:
        """Run final system tests."""
        try:
            self.logger.info("Running final system tests...")
            
            # Test 1: Executable exists and is valid
            if not self.deployment_result or not self.deployment_result.build_path:
                self.logger.warning("No executable to test")
                return False
                
            exe_path = self.deployment_result.build_path
            if not exe_path.exists():
                self.logger.error(f"Executable not found: {exe_path}")
                return False
                
            # Test 2: File size is reasonable
            size_mb = exe_path.stat().st_size / (1024 * 1024)
            if size_mb > 500:  # More than 500MB might be too large
                self.logger.warning(f"Executable size is large: {size_mb:.1f} MB")
                
            # Test 3: Installer exists (if created)
            if self.installer_path and not self.installer_path.exists():
                self.logger.error(f"Installer not found: {self.installer_path}")
                return False
                
            self.logger.info("Final tests completed successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Final tests error: {e}")
            return False
            
    def _generate_deployment_report(self, version: str):
        """Generate comprehensive deployment report."""
        try:
            report = {
                "deployment_info": {
                    "version": version,
                    "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
                    "platform": sys.platform,
                    "python_version": sys.version
                },
                "validation_results": None,
                "build_results": None,
                "installer_info": None,
                "recommendations": []
            }
            
            # Add validation results
            if self.validation_report:
                report["validation_results"] = {
                    "overall_score": self.validation_report.overall_score,
                    "passed_tests": self.validation_report.passed_tests,
                    "failed_tests": self.validation_report.failed_tests,
                    "warning_tests": self.validation_report.warning_tests,
                    "execution_time": self.validation_report.execution_time,
                    "recommendations": self.validation_report.recommendations
                }
                
            # Add build results
            if self.deployment_result:
                report["build_results"] = {
                    "success": self.deployment_result.success,
                    "build_path": str(self.deployment_result.build_path) if self.deployment_result.build_path else None,
                    "size_mb": self.deployment_result.size_mb,
                    "build_time": self.deployment_result.build_time,
                    "errors": self.deployment_result.errors,
                    "warnings": self.deployment_result.warnings
                }
                
            # Add installer info
            if self.installer_path:
                report["installer_info"] = {
                    "installer_path": str(self.installer_path),
                    "installer_exists": self.installer_path.exists()
                }
                
            # Generate recommendations
            recommendations = []
            
            if self.validation_report and self.validation_report.overall_score < 90:
                recommendations.append("Consider addressing validation warnings to improve quality score")
                
            if self.deployment_result and self.deployment_result.size_mb > 200:
                recommendations.append("Consider optimizing executable size for better distribution")
                
            if self.deployment_result and self.deployment_result.build_time > 300:
                recommendations.append("Consider optimizing build process for faster deployment")
                
            report["recommendations"] = recommendations
            
            # Save report
            report_path = self.project_root / "deployment_report.json"
            with open(report_path, 'w') as f:
                json.dump(report, f, indent=2)
                
            self.logger.info(f"Deployment report saved: {report_path}")
            
            # Print summary
            self._print_deployment_summary(report)
            
        except Exception as e:
            self.logger.error(f"Report generation error: {e}")
            
    def _print_deployment_summary(self, report: dict):
        """Print deployment summary."""
        print("\n" + "="*60)
        print("🎉 DEPLOYMENT SUMMARY")
        print("="*60)
        
        # Basic info
        info = report["deployment_info"]
        print(f"📦 Version: {info['version']}")
        print(f"🕒 Timestamp: {info['timestamp']}")
        print(f"💻 Platform: {info['platform']}")
        
        # Validation results
        if report["validation_results"]:
            val = report["validation_results"]
            print(f"\n📋 Validation Results:")
            print(f"   Score: {val['overall_score']:.1f}/100")
            print(f"   Passed: {val['passed_tests']}")
            print(f"   Failed: {val['failed_tests']}")
            print(f"   Warnings: {val['warning_tests']}")
            
        # Build results
        if report["build_results"]:
            build = report["build_results"]
            print(f"\n🔨 Build Results:")
            print(f"   Success: {'✅' if build['success'] else '❌'}")
            if build["build_path"]:
                print(f"   Executable: {Path(build['build_path']).name}")
            print(f"   Size: {build['size_mb']:.1f} MB")
            print(f"   Build Time: {build['build_time']:.1f}s")
            
        # Installer info
        if report["installer_info"]:
            installer = report["installer_info"]
            print(f"\n📦 Installer:")
            print(f"   Path: {Path(installer['installer_path']).name}")
            print(f"   Exists: {'✅' if installer['installer_exists'] else '❌'}")
            
        # Recommendations
        if report["recommendations"]:
            print(f"\n💡 Recommendations:")
            for i, rec in enumerate(report["recommendations"], 1):
                print(f"   {i}. {rec}")
                
        print("\n" + "="*60)


def main():
    """Main deployment function."""
    parser = argparse.ArgumentParser(description="Complete Deployment Manager")
    parser.add_argument("--version", default="1.0.0", help="Application version")
    parser.add_argument("--validation-level", choices=["basic", "standard", "comprehensive"],
                       default="standard", help="Validation level")
    parser.add_argument("--target", choices=["windows", "macos", "linux"],
                       help="Target platform (auto-detect if not specified)")
    parser.add_argument("--skip-validation", action="store_true", 
                       help="Skip production readiness validation")
    parser.add_argument("--skip-installer", action="store_true",
                       help="Skip installer creation")
    parser.add_argument("--project-root", help="Project root directory")
    
    args = parser.parse_args()
    
    # Determine project root
    if args.project_root:
        project_root = Path(args.project_root)
    else:
        project_root = Path(__file__).parent
        
    if not project_root.exists():
        print(f"❌ Project root not found: {project_root}")
        sys.exit(1)
        
    # Create deployment manager
    deployment_manager = CompleteDeploymentManager(project_root)
    
    # Parse arguments
    validation_level = ValidationLevel(args.validation_level)
    target_platform = DeploymentTarget(args.target) if args.target else None
    
    # Run deployment
    success = deployment_manager.deploy_complete_system(
        version=args.version,
        validation_level=validation_level,
        target_platform=target_platform,
        skip_validation=args.skip_validation,
        skip_installer=args.skip_installer
    )
    
    if success:
        print("\n🎉 Deployment completed successfully!")
        sys.exit(0)
    else:
        print("\n❌ Deployment failed!")
        sys.exit(1)


if __name__ == "__main__":
    main()
