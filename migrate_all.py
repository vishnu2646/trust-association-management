import os
import subprocess
import sys

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "tracker.settings")

apps = ['kdda', 'kddt', 'user']

commands = [
    ["python", "manage.py", "makemigrations"],
    ["python", "manage.py", "migrate", "--database=default"],
    ["python", "manage.py", "migrate", "--database=kdda_db"],
    ["python", "manage.py", "migrate", "--database=kddt_db"],
]

for command in commands:
    print(f"\n{'=' * 60}")
    print("Running:", " ".join(command))
    print("=" * 60)

    result = subprocess.run(command)

    if result.returncode != 0:
        print(f"\nCommand failed: {' '.join(command)}")
        sys.exit(result.returncode)

print("\n🎉 All migrations completed successfully!")