import subprocess
import os
import time
import json
import shutil
from pathlib import Path
from typing import Optional, List, Dict, Any
import pyautogui
import win32gui
import win32api
import win32con

class DevelopmentAutomation:
    def __init__(self):
        """Initialize development automation tools"""
        self.ide_configs = {
            'vscode': {
                'command': 'code',
                'extensions': ['.py', '.java', '.js', '.html', '.css', '.json', '.md'],
                'terminal_shortcut': 'ctrl+`'
            },
            'pycharm': {
                'command': 'pycharm',
                'extensions': ['.py'],
                'terminal_shortcut': 'alt+f12'
            },
            'eclipse': {
                'command': 'eclipse',
                'extensions': ['.java'],
                'terminal_shortcut': 'ctrl+alt+t'
            },
            'notepad++': {
                'command': 'notepad++',
                'extensions': ['.txt', '.py', '.java', '.js', '.html', '.css'],
                'terminal_shortcut': None
            }
        }
        
        self.compilers = {
            'java': 'javac',
            'python': 'python',
            'cpp': 'g++',
            'c': 'gcc',
            'nodejs': 'node'
        }
        
        print("💻 Development Automation initialized")
    
    def find_project_files(self, project_name: str, file_extension: str = None) -> List[str]:
        """Find project files by name and extension"""
        found_files = []
        
        # Common project locations
        search_paths = [
            os.path.expanduser("~/Desktop"),
            os.path.expanduser("~/Documents"),
            os.path.expanduser("~/Projects"),
            "C:/Projects",
            "C:/workspace",
            "D:/Projects"
        ]
        
        for search_path in search_paths:
            if os.path.exists(search_path):
                for root, dirs, files in os.walk(search_path):
                    # Look for project folder
                    if project_name.lower() in os.path.basename(root).lower():
                        for file in files:
                            if file_extension is None or file.endswith(file_extension):
                                found_files.append(os.path.join(root, file))
                    
                    # Look for specific files
                    for file in files:
                        if project_name.lower() in file.lower():
                            if file_extension is None or file.endswith(file_extension):
                                found_files.append(os.path.join(root, file))
        
        return found_files
    
    def open_project_in_vscode(self, project_path: str) -> bool:
        """Open project or file in VS Code"""
        try:
            if os.path.isfile(project_path):
                # Open specific file
                subprocess.Popen(['code', project_path])
                print(f"✅ Opened file in VS Code: {project_path}")
            elif os.path.isdir(project_path):
                # Open folder
                subprocess.Popen(['code', project_path])
                print(f"✅ Opened folder in VS Code: {project_path}")
            else:
                print(f"❌ Path not found: {project_path}")
                return False
            
            time.sleep(3)  # Wait for VS Code to load
            return True
            
        except Exception as e:
            print(f"❌ Failed to open VS Code: {e}")
            return False
    
    def open_file_in_ide(self, file_path: str, ide: str = 'vscode') -> bool:
        """Open file in specified IDE"""
        try:
            if ide.lower() not in self.ide_configs:
                print(f"❌ Unsupported IDE: {ide}")
                return False
            
            config = self.ide_configs[ide.lower()]
            command = config['command']
            
            # Check if file extension is supported
            file_ext = Path(file_path).suffix
            if config['extensions'] and file_ext not in config['extensions']:
                print(f"⚠ File extension {file_ext} may not be supported by {ide}")
            
            subprocess.Popen([command, file_path])
            print(f"✅ Opened {file_path} in {ide}")
            
            time.sleep(2)
            return True
            
        except Exception as e:
            print(f"❌ Failed to open {file_path} in {ide}: {e}")
            return False
    
    def compile_and_run_java(self, java_file_path: str) -> bool:
        """Compile and run Java program"""
        try:
            if not java_file_path.endswith('.java'):
                print("❌ Not a Java file")
                return False
            
            # Get file info
            file_dir = os.path.dirname(java_file_path)
            file_name = os.path.basename(java_file_path)
            class_name = file_name.replace('.java', '')
            
            print(f"☕ Compiling Java file: {file_name}")
            
            # Compile Java file
            compile_process = subprocess.run(
                ['javac', file_name],
                cwd=file_dir,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if compile_process.returncode != 0:
                print(f"❌ Compilation failed:")
                print(compile_process.stderr)
                return False
            
            print("✅ Compilation successful")
            
            # Run the compiled class
            print(f"▶️ Running Java program: {class_name}")
            
            run_process = subprocess.run(
                ['java', class_name],
                cwd=file_dir,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if run_process.returncode == 0:
                print("✅ Program executed successfully")
                print("📋 Output:")
                print(run_process.stdout)
                
                if run_process.stderr:
                    print("⚠ Warnings/Info:")
                    print(run_process.stderr)
            else:
                print(f"❌ Runtime error:")
                print(run_process.stderr)
                return False
            
            return True
            
        except subprocess.TimeoutExpired:
            print("❌ Program execution timed out")
            return False
        except Exception as e:
            print(f"❌ Java execution failed: {e}")
            return False
    
    def run_python_script(self, python_file_path: str, args: List[str] = None) -> bool:
        """Run Python script"""
        try:
            if not python_file_path.endswith('.py'):
                print("❌ Not a Python file")
                return False
            
            print(f"🐍 Running Python script: {os.path.basename(python_file_path)}")
            
            # Build command
            cmd = ['python', python_file_path]
            if args:
                cmd.extend(args)
            
            # Execute script
            process = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=60
            )
            
            if process.returncode == 0:
                print("✅ Script executed successfully")
                if process.stdout:
                    print("📋 Output:")
                    print(process.stdout)
            else:
                print("❌ Script execution failed")
                if process.stderr:
                    print("Error details:")
                    print(process.stderr)
                return False
            
            return True
            
        except subprocess.TimeoutExpired:
            print("❌ Script execution timed out")
            return False
        except Exception as e:
            print(f"❌ Python execution failed: {e}")
            return False
    
    def open_terminal_in_directory(self, directory: str) -> bool:
        """Open terminal/command prompt in specific directory"""
        try:
            if not os.path.exists(directory):
                print(f"❌ Directory not found: {directory}")
                return False
            
            # Windows Command Prompt
            subprocess.Popen(['cmd', '/k', f'cd /d "{directory}"'])
            print(f"✅ Opened terminal in: {directory}")
            return True
            
        except Exception as e:
            print(f"❌ Failed to open terminal: {e}")
            return False
    
    def create_new_project(self, project_name: str, project_type: str, location: str = None) -> bool:
        """Create new project structure"""
        try:
            if location is None:
                location = os.path.expanduser("~/Documents/Projects")
            
            project_path = os.path.join(location, project_name)
            
            # Create project directory
            os.makedirs(project_path, exist_ok=True)
            
            # Create project structure based on type
            if project_type.lower() == 'java':
                self._create_java_project(project_path, project_name)
            elif project_type.lower() == 'python':
                self._create_python_project(project_path, project_name)
            elif project_type.lower() == 'web':
                self._create_web_project(project_path, project_name)
            else:
                print(f"⚠ Unknown project type: {project_type}")
                return False
            
            print(f"✅ Created {project_type} project: {project_path}")
            return True
            
        except Exception as e:
            print(f"❌ Project creation failed: {e}")
            return False
    
    def _create_java_project(self, project_path: str, project_name: str):
        """Create Java project structure"""
        # Create directories
        src_dir = os.path.join(project_path, 'src')
        bin_dir = os.path.join(project_path, 'bin')
        os.makedirs(src_dir, exist_ok=True)
        os.makedirs(bin_dir, exist_ok=True)
        
        # Create main Java file
        main_file = os.path.join(src_dir, f"{project_name}.java")
        with open(main_file, 'w') as f:
            f.write(f'''public class {project_name} {{
    public static void main(String[] args) {{
        System.out.println("Hello from {project_name}!");
    }}
}}
''')
        
        # Create README
        readme_file = os.path.join(project_path, 'README.md')
        with open(readme_file, 'w') as f:
            f.write(f'# {project_name}\n\nA Java project created by EVA.\n')
    
    def _create_python_project(self, project_path: str, project_name: str):
        """Create Python project structure"""
        # Create main Python file
        main_file = os.path.join(project_path, f"{project_name}.py")
        with open(main_file, 'w') as f:
            f.write(f'''"""
{project_name} - Created by EVA
"""

def main():
    print("Hello from {project_name}!")

if __name__ == "__main__":
    main()
''')
        
        # Create requirements.txt
        req_file = os.path.join(project_path, 'requirements.txt')
        with open(req_file, 'w') as f:
            f.write('# Add your dependencies here\n')
        
        # Create README
        readme_file = os.path.join(project_path, 'README.md')
        with open(readme_file, 'w') as f:
            f.write(f'# {project_name}\n\nA Python project created by EVA.\n')
    
    def _create_web_project(self, project_path: str, project_name: str):
        """Create web project structure"""
        # Create directories
        css_dir = os.path.join(project_path, 'css')
        js_dir = os.path.join(project_path, 'js')
        os.makedirs(css_dir, exist_ok=True)
        os.makedirs(js_dir, exist_ok=True)
        
        # Create HTML file
        html_file = os.path.join(project_path, 'index.html')
        with open(html_file, 'w') as f:
            f.write(f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{project_name}</title>
    <link rel="stylesheet" href="css/style.css">
</head>
<body>
    <h1>Welcome to {project_name}</h1>
    <p>This project was created by EVA.</p>
    
    <script src="js/script.js"></script>
</body>
</html>
''')
        
        # Create CSS file
        css_file = os.path.join(css_dir, 'style.css')
        with open(css_file, 'w') as f:
            f.write('''body {
    font-family: Arial, sans-serif;
    margin: 0;
    padding: 20px;
    background-color: #f4f4f4;
}

h1 {
    color: #333;
    text-align: center;
}
''')
        
        # Create JS file
        js_file = os.path.join(js_dir, 'script.js')
        with open(js_file, 'w') as f:
            f.write(f'''// {project_name} JavaScript
console.log("Hello from {project_name}!");

document.addEventListener('DOMContentLoaded', function() {{
    console.log('Page loaded successfully!');
}});
''')
    
    def run_vscode_task(self, task_name: str, project_path: str) -> bool:
        """Run VS Code task (build, run, etc.)"""
        try:
            # Open VS Code with project
            self.open_project_in_vscode(project_path)
            time.sleep(2)
            
            # Open command palette
            pyautogui.hotkey('ctrl', 'shift', 'p')
            time.sleep(1)
            
            # Type task command
            pyautogui.write(f"Tasks: Run Task")
            time.sleep(1)
            pyautogui.press('enter')
            time.sleep(1)
            
            # Select specific task
            pyautogui.write(task_name)
            time.sleep(1)
            pyautogui.press('enter')
            
            print(f"✅ Executed VS Code task: {task_name}")
            return True
            
        except Exception as e:
            print(f"❌ VS Code task execution failed: {e}")
            return False
    
    def open_integrated_terminal(self, ide: str = 'vscode') -> bool:
        """Open integrated terminal in IDE"""
        try:
            if ide.lower() not in self.ide_configs:
                print(f"❌ Unsupported IDE: {ide}")
                return False
            
            terminal_shortcut = self.ide_configs[ide.lower()]['terminal_shortcut']
            
            if terminal_shortcut:
                # Parse shortcut and execute
                keys = terminal_shortcut.split('+')
                pyautogui.hotkey(*keys)
                print(f"✅ Opened integrated terminal in {ide}")
                return True
            else:
                print(f"⚠ No terminal shortcut configured for {ide}")
                return False
                
        except Exception as e:
            print(f"❌ Failed to open integrated terminal: {e}")
            return False
    
    def git_operations(self, operation: str, repo_path: str, message: str = None) -> bool:
        """Perform Git operations"""
        try:
            if not os.path.exists(os.path.join(repo_path, '.git')):
                print(f"❌ Not a Git repository: {repo_path}")
                return False
            
            if operation == 'status':
                result = subprocess.run(['git', 'status'], cwd=repo_path, capture_output=True, text=True)
            elif operation == 'add':
                result = subprocess.run(['git', 'add', '.'], cwd=repo_path, capture_output=True, text=True)
            elif operation == 'commit':
                if not message:
                    message = "Commit made by EVA"
                result = subprocess.run(['git', 'commit', '-m', message], cwd=repo_path, capture_output=True, text=True)
            elif operation == 'push':
                result = subprocess.run(['git', 'push'], cwd=repo_path, capture_output=True, text=True)
            elif operation == 'pull':
                result = subprocess.run(['git', 'pull'], cwd=repo_path, capture_output=True, text=True)
            else:
                print(f"❌ Unsupported Git operation: {operation}")
                return False
            
            if result.returncode == 0:
                print(f"✅ Git {operation} successful")
                if result.stdout:
                    print(result.stdout)
                return True
            else:
                print(f"❌ Git {operation} failed")
                if result.stderr:
                    print(result.stderr)
                return False
                
        except Exception as e:
            print(f"❌ Git operation failed: {e}")
            return False
