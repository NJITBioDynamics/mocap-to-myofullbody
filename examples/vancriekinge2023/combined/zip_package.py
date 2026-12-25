"""checksums.txt of the package and its zip, replaced.  python zip_package.py PACKAGE_DIR"""
import hashlib, os, sys, zipfile
P = os.path.abspath(sys.argv[1]); top = os.path.basename(P)
F = sorted(os.path.relpath(os.path.join(d, f), P) for d, _, fs in os.walk(P) for f in fs if f != "checksums.txt" and not f.endswith(".pyc"))
with open(P + "/checksums.txt", "w") as o:
  for f in F: o.write(f"{hashlib.sha256(open(os.path.join(P, f), 'rb').read()).hexdigest()}  {f}\n")
with zipfile.ZipFile(P + ".zip.part", "w") as z:
  for f in F + ["checksums.txt"]:
    z.write(os.path.join(P, f), f"{top}/{f}", zipfile.ZIP_STORED if f.endswith(".npz") else zipfile.ZIP_DEFLATED)
os.replace(P + ".zip.part", P + ".zip"); print(len(F) + 1, "files")
