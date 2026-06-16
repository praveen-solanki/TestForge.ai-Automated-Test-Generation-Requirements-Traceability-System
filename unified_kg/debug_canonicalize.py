import sys
import os
sys.path.append(os.getcwd())
from track1 import stage3_canonicalize
from neo4j_driver import driver

print("Starting manual canonicalize run...")
stage3_canonicalize.run()
print("Done!")
