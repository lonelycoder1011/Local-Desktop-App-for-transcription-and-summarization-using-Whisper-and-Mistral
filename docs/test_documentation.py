#!/usr/bin/env python3
"""
Documentation Testing Suite

This module provides comprehensive testing for all documentation files,
including link validation, code example verification, and completeness checks.
"""

import os
import re
import sys
import ast
import json
import unittest
from pathlib import Path
from typing import List, Dict, Set, Tuple
from urllib.parse import urlparse
import subprocess
import tempfile
import shutil

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))


class DocumentationTester:
    """Main class for testing documentation completeness and accuracy."""
    
    def __init__(self, docs_dir: Path):
        self.docs_dir = docs_dir
        self.project_root = docs_dir.parent
        self.src_dir = self.project_root / 'src'
        self.errors = []
        self.warnings = []
        
    def run_all_tests(self) -> Dict[str, any]:
        """Run all documentation tests and return results."""
        results = {
            'link_validation': self.validate_links(),
            'code_examples': self.verify_code_examples(),
            'completeness': self.check_completeness(),
            'consistency': self.check_consistency(),
            'installation_validation': self.validate_installation_guide(),
            'errors': self.errors,
            'warnings': self.warnings
        }
        return results
    
    def validate_links(self) -> Dict[str, List[str]]:
        """Validate all internal and external links in documentation."""
        print("Validating documentation links...")
        
        link_results = {
            'valid_internal': [],
            'invalid_internal': [],
            'valid_external': [],
            'invalid_external': [],
            'missing_files': []
        }
        
        # Find all markdown files
        md_files = list(self.docs_dir.glob('*.md'))
        
        for md_file in md_files:
            content = md_file.read_text(encoding='utf-8')
            
            # Find all markdown links [text](url)
            links = re.findall(r'\[([^\]]+)\]\(([^)]+)\)', content)
            
            for link_text, link_url in links:
                if link_url.startswith('http'):
                    # External link - just mark as found for now
                    link_results['valid_external'].append(f"{md_file.name}: {link_url}")
                elif link_url.startswith('#'):
                    # Internal anchor - validate section exists
                    if self._validate_anchor(content, link_url[1:]):
                        link_results['valid_internal'].append(f"{md_file.name}: {link_url}")
                    else:
                        link_results['invalid_internal'].append(f"{md_file.name}: {link_url}")
                        self.errors.append(f"Invalid anchor in {md_file.name}: {link_url}")
                else:
                    # File link - validate file exists
                    target_file = self.docs_dir / link_url
                    if target_file.exists():
                        link_results['valid_internal'].append(f"{md_file.name}: {link_url}")
                    else:
                        link_results['invalid_internal'].append(f"{md_file.name}: {link_url}")
                        link_results['missing_files'].append(str(target_file))
                        self.errors.append(f"Missing file referenced in {md_file.name}: {link_url}")
        
        return link_results
    
    def _validate_anchor(self, content: str, anchor: str) -> bool:
        """Check if an anchor exists in the content."""
        # Convert anchor to expected header format
        expected_headers = [
            f"# {anchor.replace('-', ' ').title()}",
            f"## {anchor.replace('-', ' ').title()}",
            f"### {anchor.replace('-', ' ').title()}",
            f"#### {anchor.replace('-', ' ').title()}",
            anchor.replace('-', ' ').lower(),
            anchor.replace('-', ' ').title()
        ]
        
        content_lower = content.lower()
        for header in expected_headers:
            if header.lower() in content_lower:
                return True
        return False
    
    def verify_code_examples(self) -> Dict[str, List[str]]:
        """Verify that code examples in documentation are syntactically correct."""
        print("Verifying code examples...")
        
        code_results = {
            'valid_examples': [],
            'invalid_examples': [],
            'import_errors': [],
            'syntax_errors': []
        }
        
        md_files = list(self.docs_dir.glob('*.md'))
        
        for md_file in md_files:
            content = md_file.read_text(encoding='utf-8')
            
            # Find all Python code blocks
            python_blocks = re.findall(r'```python\n(.*?)\n```', content, re.DOTALL)
            
            for i, code_block in enumerate(python_blocks):
                try:
                    # Try to parse the code
                    ast.parse(code_block)
                    code_results['valid_examples'].append(f"{md_file.name}: Block {i+1}")
                    
                    # Check for imports that might not exist
                    self._check_imports(code_block, md_file.name, i+1, code_results)
                    
                except SyntaxError as e:
                    code_results['invalid_examples'].append(f"{md_file.name}: Block {i+1}")
                    code_results['syntax_errors'].append(f"{md_file.name} Block {i+1}: {str(e)}")
                    self.errors.append(f"Syntax error in {md_file.name} code block {i+1}: {str(e)}")
        
        return code_results
    
    def _check_imports(self, code: str, filename: str, block_num: int, results: Dict):
        """Check if imports in code examples are valid."""
        try:
            tree = ast.parse(code)
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        if alias.name.startswith('src.'):
                            # Check if the module exists
                            module_path = alias.name.replace('.', '/')
                            if not (self.src_dir / f"{module_path}.py").exists():
                                results['import_errors'].append(
                                    f"{filename} Block {block_num}: {alias.name}"
                                )
                                self.warnings.append(
                                    f"Import may not exist in {filename} block {block_num}: {alias.name}"
                                )
                elif isinstance(node, ast.ImportFrom):
                    if node.module and node.module.startswith('src.'):
                        module_path = node.module.replace('.', '/')
                        if not (self.src_dir / f"{module_path}.py").exists():
                            results['import_errors'].append(
                                f"{filename} Block {block_num}: {node.module}"
                            )
                            self.warnings.append(
                                f"Import may not exist in {filename} block {block_num}: {node.module}"
                            )
        except Exception as e:
            # If we can't parse for imports, that's okay
            pass
    
    def check_completeness(self) -> Dict[str, any]:
        """Check if documentation covers all major components."""
        print("Checking documentation completeness...")
        
        completeness = {
            'required_files': {
                'installation.md': self._check_file_exists('installation.md'),
                'user_guide.md': self._check_file_exists('user_guide.md'),
                'api_reference.md': self._check_file_exists('api_reference.md'),
                'architecture.md': self._check_file_exists('architecture.md')
            },
            'api_coverage': self._check_api_coverage(),
            'component_coverage': self._check_component_coverage(),
            'missing_sections': []
        }
        
        # Check for required sections in each file
        required_sections = {
            'installation.md': [
                'system requirements', 'installation', 'configuration', 
                'troubleshooting', 'verification'
            ],
            'user_guide.md': [
                'getting started', 'audio processing', 'document processing',
                'search', 'settings', 'tips'
            ],
            'api_reference.md': [
                'core components', 'audio processing', 'document processing',
                'search', 'configuration', 'examples'
            ],
            'architecture.md': [
                'overview', 'system architecture', 'component design',
                'data flow', 'performance', 'security'
            ]
        }
        
        for filename, sections in required_sections.items():
            if completeness['required_files'][filename]:
                missing = self._check_required_sections(filename, sections)
                if missing:
                    completeness['missing_sections'].extend([f"{filename}: {s}" for s in missing])
        
        return completeness
    
    def _check_file_exists(self, filename: str) -> bool:
        """Check if a required documentation file exists."""
        exists = (self.docs_dir / filename).exists()
        if not exists:
            self.errors.append(f"Required documentation file missing: {filename}")
        return exists
    
    def _check_api_coverage(self) -> Dict[str, bool]:
        """Check if API documentation covers all major classes."""
        api_file = self.docs_dir / 'api_reference.md'
        if not api_file.exists():
            return {}
        
        content = api_file.read_text(encoding='utf-8').lower()
        
        # Major classes that should be documented
        major_classes = [
            'audioprocessor', 'documentprocessor', 'searchquerysystem',
            'vectorstore', 'embeddinghandler', 'llmhandler', 'textprocessor',
            'contentsummarizer', 'whisperhandler', 'mainwindow', 'audiotab',
            'documenttab', 'settings', 'errorhandler'
        ]
        
        coverage = {}
        for class_name in major_classes:
            coverage[class_name] = class_name.lower() in content
            if not coverage[class_name]:
                self.warnings.append(f"API documentation missing for: {class_name}")
        
        return coverage
    
    def _check_component_coverage(self) -> Dict[str, bool]:
        """Check if all major components are covered in documentation."""
        # Find all Python files in src directory
        python_files = []
        for root, dirs, files in os.walk(self.src_dir):
            for file in files:
                if file.endswith('.py') and not file.startswith('__'):
                    python_files.append(Path(root) / file)
        
        # Check if major modules are mentioned in documentation
        major_modules = [
            'audio_processor', 'document_processor', 'search_query_system',
            'vector_store', 'embedding_handler', 'llm_handler', 'text_processor',
            'content_summarization', 'whisper_handler', 'main_window',
            'audio_tab', 'document_tab', 'settings', 'error_handler'
        ]
        
        # Read all documentation content
        all_docs_content = ""
        for md_file in self.docs_dir.glob('*.md'):
            all_docs_content += md_file.read_text(encoding='utf-8').lower()
        
        coverage = {}
        for module in major_modules:
            coverage[module] = module.replace('_', '') in all_docs_content.replace('_', '')
            if not coverage[module]:
                self.warnings.append(f"Component not covered in documentation: {module}")
        
        return coverage
    
    def _check_required_sections(self, filename: str, required_sections: List[str]) -> List[str]:
        """Check if a file contains all required sections."""
        file_path = self.docs_dir / filename
        if not file_path.exists():
            return required_sections
        
        content = file_path.read_text(encoding='utf-8').lower()
        missing_sections = []
        
        for section in required_sections:
            # Check various header formats
            section_patterns = [
                f"# {section}",
                f"## {section}",
                f"### {section}",
                section.replace(' ', ''),
                section.replace(' ', '-')
            ]
            
            found = any(pattern.lower() in content for pattern in section_patterns)
            if not found:
                missing_sections.append(section)
                self.warnings.append(f"Missing section in {filename}: {section}")
        
        return missing_sections
    
    def check_consistency(self) -> Dict[str, List[str]]:
        """Check consistency across documentation files."""
        print("Checking documentation consistency...")
        
        consistency = {
            'version_consistency': [],
            'naming_consistency': [],
            'cross_references': []
        }
        
        # Check version consistency
        version_pattern = r'Version:\s*([0-9.]+)'
        versions_found = {}
        
        for md_file in self.docs_dir.glob('*.md'):
            content = md_file.read_text(encoding='utf-8')
            versions = re.findall(version_pattern, content)
            if versions:
                versions_found[md_file.name] = versions[0]
        
        # Check if all versions are the same
        unique_versions = set(versions_found.values())
        if len(unique_versions) > 1:
            consistency['version_consistency'].append(f"Inconsistent versions: {versions_found}")
            self.warnings.append(f"Version inconsistency found: {versions_found}")
        
        # Check naming consistency for major components
        component_names = [
            'AudioProcessor', 'DocumentProcessor', 'SearchQuerySystem',
            'VectorStore', 'EmbeddingHandler', 'LLMHandler'
        ]
        
        all_content = ""
        for md_file in self.docs_dir.glob('*.md'):
            all_content += md_file.read_text(encoding='utf-8')
        
        for component in component_names:
            # Check for inconsistent naming (camelCase vs snake_case, etc.)
            variations = [
                component,
                component.lower(),
                re.sub(r'([A-Z])', r'_\1', component).lower().lstrip('_'),
                component.replace('Handler', 'handler')
            ]
            
            found_variations = [v for v in variations if v in all_content]
            if len(found_variations) > 2:  # Allow some variation
                consistency['naming_consistency'].append(f"{component}: {found_variations}")
        
        return consistency
    
    def validate_installation_guide(self) -> Dict[str, any]:
        """Validate installation procedures in the installation guide."""
        print("Validating installation procedures...")
        
        validation = {
            'command_validation': [],
            'file_references': [],
            'system_requirements': [],
            'missing_steps': []
        }
        
        install_file = self.docs_dir / 'installation.md'
        if not install_file.exists():
            self.errors.append("Installation guide not found")
            return validation
        
        content = install_file.read_text(encoding='utf-8')
        
        # Find all command blocks
        command_blocks = re.findall(r'```(?:bash|cmd|powershell)\n(.*?)\n```', content, re.DOTALL)
        
        for i, commands in enumerate(command_blocks):
            # Basic validation of common commands
            lines = commands.strip().split('\n')
            for line in lines:
                line = line.strip()
                if line.startswith('#') or not line:
                    continue
                
                # Check for common issues
                if 'pip install' in line and '-r requirements.txt' in line:
                    # Check if requirements.txt exists
                    req_file = self.project_root / 'requirements.txt'
                    if req_file.exists():
                        validation['command_validation'].append(f"Valid: {line}")
                    else:
                        validation['missing_steps'].append(f"requirements.txt not found for: {line}")
                        self.warnings.append("requirements.txt referenced but not found")
                
                elif 'git clone' in line:
                    validation['command_validation'].append(f"Git command: {line}")
                
                elif line.startswith('python') or line.startswith('pip'):
                    validation['command_validation'].append(f"Python command: {line}")
        
        # Check for system requirements section
        if 'system requirements' not in content.lower():
            validation['missing_steps'].append("System requirements section missing")
            self.warnings.append("Installation guide missing system requirements")
        
        # Check for troubleshooting section
        if 'troubleshooting' not in content.lower():
            validation['missing_steps'].append("Troubleshooting section missing")
            self.warnings.append("Installation guide missing troubleshooting section")
        
        return validation


class TestDocumentation(unittest.TestCase):
    """Unit tests for documentation validation."""
    
    @classmethod
    def setUpClass(cls):
        """Set up test environment."""
        cls.docs_dir = Path(__file__).parent
        cls.tester = DocumentationTester(cls.docs_dir)
    
    def test_required_files_exist(self):
        """Test that all required documentation files exist."""
        required_files = [
            'installation.md',
            'user_guide.md', 
            'api_reference.md',
            'architecture.md'
        ]
        
        for filename in required_files:
            with self.subTest(filename=filename):
                file_path = self.docs_dir / filename
                self.assertTrue(file_path.exists(), f"Required file missing: {filename}")
                self.assertGreater(file_path.stat().st_size, 1000, 
                                 f"File too small (likely empty): {filename}")
    
    def test_link_validation(self):
        """Test that all internal links are valid."""
        results = self.tester.validate_links()
        
        # Should have no invalid internal links
        self.assertEqual(len(results['invalid_internal']), 0,
                        f"Invalid internal links found: {results['invalid_internal']}")
        
        # Should have no missing files
        self.assertEqual(len(results['missing_files']), 0,
                        f"Missing referenced files: {results['missing_files']}")
    
    def test_code_examples_valid(self):
        """Test that all code examples are syntactically correct."""
        results = self.tester.verify_code_examples()
        
        # Should have no syntax errors
        self.assertEqual(len(results['syntax_errors']), 0,
                        f"Syntax errors in code examples: {results['syntax_errors']}")
        
        # Should have at least some valid examples
        self.assertGreater(len(results['valid_examples']), 0,
                          "No valid code examples found")
    
    def test_api_coverage(self):
        """Test that API documentation covers major components."""
        results = self.tester.check_completeness()
        
        # Check that major components are covered
        api_coverage = results['api_coverage']
        major_components = ['audioprocessor', 'documentprocessor', 'searchquerysystem']
        
        for component in major_components:
            with self.subTest(component=component):
                self.assertTrue(api_coverage.get(component, False),
                              f"API documentation missing for: {component}")
    
    def test_installation_guide_completeness(self):
        """Test that installation guide has all necessary sections."""
        results = self.tester.validate_installation_guide()
        
        # Should have minimal missing steps
        self.assertLessEqual(len(results['missing_steps']), 2,
                           f"Too many missing installation steps: {results['missing_steps']}")
    
    def test_documentation_consistency(self):
        """Test consistency across documentation files."""
        results = self.tester.check_consistency()
        
        # Version should be consistent
        self.assertEqual(len(results['version_consistency']), 0,
                        f"Version inconsistencies: {results['version_consistency']}")


def generate_documentation_report(results: Dict[str, any], output_file: Path):
    """Generate a comprehensive documentation test report."""
    
    report = {
        'summary': {
            'total_errors': len(results['errors']),
            'total_warnings': len(results['warnings']),
            'tests_passed': 0,
            'tests_failed': 0
        },
        'details': results,
        'recommendations': []
    }
    
    # Count passed/failed tests
    for test_category, test_results in results.items():
        if test_category in ['errors', 'warnings']:
            continue
        
        if isinstance(test_results, dict):
            for test_name, test_result in test_results.items():
                if isinstance(test_result, bool):
                    if test_result:
                        report['summary']['tests_passed'] += 1
                    else:
                        report['summary']['tests_failed'] += 1
                elif isinstance(test_result, list) and len(test_result) == 0:
                    report['summary']['tests_passed'] += 1
                elif isinstance(test_result, list) and len(test_result) > 0:
                    report['summary']['tests_failed'] += 1
    
    # Generate recommendations
    if results['errors']:
        report['recommendations'].append("Fix all errors before release")
    
    if len(results['warnings']) > 10:
        report['recommendations'].append("Consider addressing warnings for better documentation quality")
    
    if report['summary']['tests_failed'] > report['summary']['tests_passed']:
        report['recommendations'].append("Documentation needs significant improvement")
    
    # Write report
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2, default=str)
    
    return report


def main():
    """Main function to run documentation tests."""
    docs_dir = Path(__file__).parent
    
    print("Starting documentation validation...")
    print("=" * 50)
    
    # Run tests
    tester = DocumentationTester(docs_dir)
    results = tester.run_all_tests()
    
    # Generate report
    report_file = docs_dir / 'documentation_test_report.json'
    report = generate_documentation_report(results, report_file)
    
    # Print summary
    print("\nDocumentation Test Summary:")
    print("=" * 30)
    print(f"Tests Passed: {report['summary']['tests_passed']}")
    print(f"Tests Failed: {report['summary']['tests_failed']}")
    print(f"Errors: {report['summary']['total_errors']}")
    print(f"Warnings: {report['summary']['total_warnings']}")
    
    if results['errors']:
        print("\nErrors:")
        for error in results['errors'][:10]:  # Show first 10
            print(f"  - {error}")
        if len(results['errors']) > 10:
            print(f"  ... and {len(results['errors']) - 10} more")
    
    if results['warnings']:
        print("\nWarnings:")
        for warning in results['warnings'][:5]:  # Show first 5
            print(f"  - {warning}")
        if len(results['warnings']) > 5:
            print(f"  ... and {len(results['warnings']) - 5} more")
    
    print(f"\nDetailed report saved to: {report_file}")
    
    # Run unit tests
    print("\nRunning unit tests...")
    unittest.main(argv=[''], exit=False, verbosity=2)
    
    return report['summary']['total_errors'] == 0


if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
