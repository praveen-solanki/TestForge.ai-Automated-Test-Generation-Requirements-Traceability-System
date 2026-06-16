import os
import subprocess
import shutil
import re

def validate_github_url(url):
    """
    Basic validation for public GitHub repository URL.
    """
    pattern = r"^https://github\.com/[\w\d\-.]+/(?P<repo>[\w\d\-.]+)(?:\.git)?/?$"
    match = re.match(pattern, url)
    if not match:
        return None
    return match.group("repo")

def clone_repo(url, target_dir):
    """
    Clones a public GitHub repo with depth 1.
    """
    if os.path.exists(target_dir):
        # Clean up existing clone if any
        shutil.rmtree(target_dir)
    
    os.makedirs(target_dir, exist_ok=True)
    
    try:
        # Shallow clone for speed and size
        subprocess.check_call([
            "git", "clone", "--depth", "1", url, target_dir
        ])
        return True
    except Exception as e:
        print(f"Error cloning repo {url}: {e}")
        return False

def count_python_files(target_dir):
    """
    Counts .py files to prevent processing massive repos.
    """
    count = 0
    for root, _, files in os.walk(target_dir):
        for file in files:
            if file.endswith(".py"):
                count += 1
    return count

def get_repo_size_kb(target_dir):
    """
    Calculates total size of the directory in KB.
    """
    total_size = 0
    for root, _, files in os.walk(target_dir):
        for f in files:
            fp = os.path.join(root, f)
            # skip if it's a symbolic link
            if not os.path.islink(fp):
                total_size += os.path.getsize(fp)
    return total_size // 1024
