#!/usr/bin/env python3
"""
Square.rb - Unofficial Ruby runtime for SquareCloud
A Python-based Ruby script executor that runs Ruby code without requiring Ruby installation
"""

import os
import sys
import subprocess
import platform
import zipfile
import tarfile
import shutil
import json
import tempfile
from pathlib import Path
from typing import Optional, Dict, List, Tuple
import threading
import queue
import time
from dotenv import load_dotenv

class RubyRuntime:
    def __init__(self):
        self.project_root = Path(__file__).parent
        self.ruby_dir = self.project_root / "ruby_runtime"
        self.ruby_binary = None
        self.gem_home = self.ruby_dir / "gems"
        self.bundle_path = self.ruby_dir / "bundle"
        
        # Load .env file if it exists
        self.load_environment()
        
    def detect_platform(self) -> str:
        """Detect the current platform and architecture"""
        system = platform.system().lower()
        machine = platform.machine().lower()
        
        if system == "windows":
            return "windows-x64" if "64" in machine else "windows-x86"
        elif system == "darwin":
            return "macos-arm64" if "arm" in machine else "macos-x64"
        elif system == "linux":
            return "linux-x64" if "64" in machine else "linux-x86"
        else:
            raise RuntimeError(f"Unsupported platform: {system}-{machine}")
    
    def load_environment(self):
        """Load .env file if it exists"""
        env_file = self.project_root / '.env'
        if env_file.exists():
            load_dotenv(env_file)
            print(f"Loaded environment from {env_file}")
    
    def download_ruby_runtime(self, platform_name: str) -> bool:
        """Download appropriate Ruby runtime for the platform"""
        print(f"Downloading Ruby runtime for {platform_name}...")
        
        # Updated Ruby 3.2.9 download URLs for different platforms
        ruby_urls = {
            "windows-x64": "https://github.com/oneclick/rubyinstaller2/releases/download/RubyInstaller-3.2.9-1/rubyinstaller-3.2.9-1-x64.7z",
             "windows-x86": "https://github.com/oneclick/rubyinstaller2/releases/download/RubyInstaller-3.2.9-1/rubyinstaller-3.2.9-1-x86.7z",
            "macos-x64": "https://cache.ruby-lang.org/pub/ruby/3.2/ruby-3.2.9.tar.gz",
            "macos-arm64": "https://cache.ruby-lang.org/pub/ruby/3.2/ruby-3.2.9.tar.gz",
            "linux-x64": "https://cache.ruby-lang.org/pub/ruby/3.2/ruby-3.2.9.tar.gz",
            "linux-x86": "https://cache.ruby-lang.org/pub/ruby/3.2/ruby-3.2.9.tar.gz"
        }
        
        if platform_name not in ruby_urls:
            print(f"No precompiled Ruby available for {platform_name}")
            return False
        
        try:
            import urllib.request
            import urllib.error
            
            url = ruby_urls[platform_name]
            filename = url.split('/')[-1]
            download_path = self.project_root / filename
            
            print(f"Downloading from: {url}")
            urllib.request.urlretrieve(url, download_path)
            
            # Extract the archive
            self.extract_archive(download_path, self.ruby_dir)
            download_path.unlink()  # Remove downloaded file
            
            return True
            
        except Exception as e:
            print(f"Failed to download Ruby runtime: {e}")
            return False
    
    def extract_archive(self, archive_path: Path, extract_to: Path):
        """Extract archive file"""
        extract_to.mkdir(parents=True, exist_ok=True)
        
        if archive_path.suffix == '.7z':
            # For Windows, we need 7z or similar
            try:
                subprocess.run(['7z', 'x', str(archive_path), f'-o{extract_to}', '-y'], check=True)
            except (subprocess.CalledProcessError, FileNotFoundError):
                # Try with built-in tar if 7z not available
                try:
                    subprocess.run(['tar', '-xf', str(archive_path), '-C', str(extract_to)], check=True)
                except:
                    raise RuntimeError("Cannot extract .7z file. Please install 7-zip or p7zip")
        elif archive_path.suffix in ['.gz', '.tar', '.tar.gz']:
            with tarfile.open(archive_path, 'r:*') as tar:
                tar.extractall(extract_to)
        elif archive_path.suffix == '.zip':
            with zipfile.ZipFile(archive_path, 'r') as zip_ref:
                zip_ref.extractall(extract_to)
    
    def find_ruby_binary(self) -> Optional[Path]:
        """Find the Ruby binary in the runtime directory"""
        if not self.ruby_dir.exists():
            return None
        
        # Common Ruby binary names and locations
        binary_names = ['ruby.exe', 'ruby', 'bin/ruby.exe', 'bin/ruby']
        
        for name in binary_names:
            binary_path = self.ruby_dir / name
            if binary_path.exists() and binary_path.is_file():
                return binary_path
        
        # Search recursively
        for root, dirs, files in os.walk(self.ruby_dir):
            for file in files:
                if file.lower() in ['ruby.exe', 'ruby']:
                    path = Path(root) / file
                    if path.is_file():
                        return path
        
        return None
    
    def setup_ruby_environment(self):
        """Setup Ruby environment variables"""
        if not self.ruby_binary:
            raise RuntimeError("Ruby binary not found")
        
        # Create gem directories
        self.gem_home.mkdir(parents=True, exist_ok=True)
        self.bundle_path.mkdir(parents=True, exist_ok=True)
        
        # Set environment variables
        ruby_bin_dir = self.ruby_binary.parent
        
        # Update PATH
        if platform.system() == "Windows":
            os.environ['PATH'] = f"{ruby_bin_dir};{os.environ.get('PATH', '')}"
        else:
            os.environ['PATH'] = f"{ruby_bin_dir}:{os.environ.get('PATH', '')}"
        
        # Ruby environment variables
        os.environ['GEM_HOME'] = str(self.gem_home)
        os.environ['GEM_PATH'] = str(self.gem_home)
        os.environ['BUNDLE_PATH'] = str(self.bundle_path)
        os.environ['RUBYOPT'] = "-W0"  # Suppress warnings
    
    def install_bundler(self):
        """Install bundler gem"""
        print("Installing Bundler...")
        try:
            result = subprocess.run([
                str(self.ruby_binary), '-S', 'gem', 'install', 'bundler', '--no-document'
            ], capture_output=True, text=True, timeout=60)
            
            if result.returncode != 0:
                print(f"Bundler installation warning: {result.stderr}")
            else:
                print("Bundler installed successfully")
                
        except subprocess.TimeoutExpired:
            print("Bundler installation timed out")
        except Exception as e:
            print(f"Bundler installation failed: {e}")
    
    def install_gems(self, gemfile_path: Optional[Path] = None):
        """Install gems from Gemfile if present"""
        if not gemfile_path:
            gemfile_path = self.project_root / "Gemfile"
        
        if not gemfile_path.exists():
            return
        
        print("Installing gems from Gemfile...")
        try:
            # Change to project directory for bundle install
            original_cwd = os.getcwd()
            os.chdir(self.project_root)
            
            result = subprocess.run([
                str(self.ruby_binary), '-S', 'bundle', 'install', '--path', str(self.bundle_path)
            ], capture_output=True, text=True, timeout=300)  # 5 minutes timeout
            
            os.chdir(original_cwd)
            
            if result.returncode != 0:
                print(f"Bundle install failed: {result.stderr}")
            else:
                print("Gems installed successfully")
                
        except subprocess.TimeoutExpired:
            print("Bundle install timed out")
        except Exception as e:
            print(f"Bundle install failed: {e}")
    
    def execute_ruby_script(self, script_path: Path, args: List[str] = None) -> Tuple[int, str, str]:
        """Execute a Ruby script and capture output"""
        if not self.ruby_binary:
            raise RuntimeError("Ruby binary not available")
        
        if not script_path.exists():
            raise FileNotFoundError(f"Ruby script not found: {script_path}")
        
        cmd = [str(self.ruby_binary), str(script_path)]
        if args:
            cmd.extend(args)
        
        print(f"Executing: {' '.join(cmd)}")
        
        try:
            # Set up environment
            env = os.environ.copy()
            env.update({
                'GEM_HOME': str(self.gem_home),
                'GEM_PATH': str(self.gem_home),
                'BUNDLE_PATH': str(self.bundle_path),
                'RUBYOPT': '-W0'
            })
            
            # Execute with timeout
            result = subprocess.run(
                cmd, 
                capture_output=True, 
                text=True, 
                env=env,
                cwd=script_path.parent,
                timeout=300  # 5 minutes timeout
            )
            
            return result.returncode, result.stdout, result.stderr
            
        except subprocess.TimeoutExpired:
            return -1, "", "Ruby script execution timed out after 5 minutes"
        except Exception as e:
            return -1, "", f"Execution failed: {str(e)}"
    
    def run_interactive_ruby(self, script_content: str) -> Tuple[int, str, str]:
        """Run Ruby code interactively"""
        if not self.ruby_binary:
            raise RuntimeError("Ruby binary not available")
        
        try:
            # Create temporary Ruby file
            with tempfile.NamedTemporaryFile(mode='w', suffix='.rb', delete=False) as f:
                f.write(script_content)
                temp_script = Path(f.name)
            
            # Execute the temporary script
            result = self.execute_ruby_script(temp_script)
            
            # Clean up
            temp_script.unlink()
            
            return result
            
        except Exception as e:
            return -1, "", f"Interactive execution failed: {str(e)}"
    
    def ensure_ruby_available(self) -> bool:
        """Ensure Ruby runtime is available, download if necessary"""
        # Check if Ruby binary exists
        self.ruby_binary = self.find_ruby_binary()
        if self.ruby_binary:
            print(f"Found Ruby binary: {self.ruby_binary}")
            return True
        
        # Try to download Ruby runtime
        platform_name = self.detect_platform()
        if self.download_ruby_runtime(platform_name):
            self.ruby_binary = self.find_ruby_binary()
            if self.ruby_binary:
                print(f"Downloaded Ruby binary: {self.ruby_binary}")
                return True
        
        print("Ruby runtime not available. Please place a Ruby binary in the ruby_runtime directory.")
        return False

def print_usage():
    """Print usage instructions"""
    print("""
Square.rb - Unofficial Ruby runtime for SquareCloud

Usage:
    python main.py <ruby_script.rb> [args...]  - Execute a Ruby script
    python main.py --interactive                 - Start interactive Ruby mode
    python main.py --install-gems               - Install gems from Gemfile
    python main.py --help                       - Show this help

Examples:
    python main.py hello.rb
    python main.py app.rb --port 3000
    python main.py --interactive
    
Features:
    - Runs Ruby scripts without Ruby installation
    - Automatic gem installation from Gemfile
    - Interactive Ruby mode
    - Cross-platform support (Windows, macOS, Linux)
    - Portable Ruby runtime management
""")

def find_default_script() -> Optional[Path]:
    """Find the default Ruby script (start.rb)"""
    default_names = ['start.rb', 'main.rb', 'app.rb', 'index.rb']
    
    for name in default_names:
        script_path = Path.cwd() / name
        if script_path.exists():
            return script_path
    
    # Also check in common subdirectories
    common_dirs = ['src', 'app', 'lib', 'scripts']
    for dir_name in common_dirs:
        dir_path = Path.cwd() / dir_name
        if dir_path.exists():
            for name in default_names:
                script_path = dir_path / name
                if script_path.exists():
                    return script_path
    
    return None

def main():
    """Main entry point"""
    if len(sys.argv) < 2 or '--help' in sys.argv or '-h' in sys.argv:
        # Try to find default script first
        default_script = find_default_script()
        if default_script:
            print(f"Found default script: {default_script}")
            # Modify sys.argv to include the found script
            sys.argv.insert(1, str(default_script))
        else:
            print_usage()
            return
    
    try:
        # Initialize Ruby runtime
        runtime = RubyRuntime()
        
        # Ensure Ruby is available
        if not runtime.ensure_ruby_available():
            return 1
        
        # Setup environment
        runtime.setup_ruby_environment()
        
        # Install bundler
        runtime.install_bundler()
        
        # Automatically install gems from Gemfile if present
        runtime.install_gems()
        
        # Handle different modes
        if '--interactive' in sys.argv:
            print("Square.rb Interactive Ruby Mode")
            print("Type 'exit' or 'quit' to exit")
            print("-" * 40)
            
            while True:
                try:
                    code = input("ruby> ")
                    if code.lower() in ['exit', 'quit']:
                        break
                    
                    if code.strip():
                        exit_code, stdout, stderr = runtime.run_interactive_ruby(code)
                        
                        if stdout:
                            print(stdout.rstrip())
                        if stderr:
                            print(f"Error: {stderr.rstrip()}", file=sys.stderr)
                    
                except KeyboardInterrupt:
                    print("\nUse 'exit' or 'quit' to exit")
                    continue
                except EOFError:
                    break
            
            return 0
        
        elif '--install-gems' in sys.argv:
            runtime.install_gems()
            return 0
        
        else:
            # Execute Ruby script
            script_path = Path(sys.argv[1])
            if not script_path.is_absolute():
                script_path = Path.cwd() / script_path
            
            if not script_path.exists():
                print(f"Error: Ruby script not found: {script_path}")
                return 1
            
            # Execute the script (gems already installed automatically)
            args = sys.argv[2:] if len(sys.argv) > 2 else []
            exit_code, stdout, stderr = runtime.execute_ruby_script(script_path, args)
            
            # Print output
            if stdout:
                print(stdout, end='')
            if stderr:
                print(stderr, end='', file=sys.stderr)
            
            return exit_code
    
    except KeyboardInterrupt:
        print("\nInterrupted by user")
        return 130
    except Exception as e:
        print(f"Error: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(main())