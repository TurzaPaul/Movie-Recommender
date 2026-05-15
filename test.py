import os
print("Current dir:", os.getcwd())
print("Artifacts exists:", os.path.exists('./artifacts/'))
if os.path.exists('./artifacts/'):
    print("Files:", os.listdir('./artifacts/'))
else:
    print("ARTIFACTS FOLDER NOT FOUND")