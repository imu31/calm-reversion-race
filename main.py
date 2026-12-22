"""Grader entrypoint: copy PREDICTED.json next to this file to /output."""
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
os.makedirs("/output", exist_ok=True)
shutil.copyfile(os.path.join(HERE, "PREDICTED.json"), "/output/PREDICTED.json")
