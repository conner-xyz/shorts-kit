"""Download the CC0 instrument samples the music plays into music/samples/ (or SHORTS_KIT_SAMPLES).

  python3 music/get_samples.py                  every instrument the kinds in score.py use (about 500 MB)
  python3 music/get_samples.py --all            also the upright piano and the rest of sampler.INSTRUMENTS (about 900 MB)
  python3 music/get_samples.py kalimba glock    only these instruments

The samples come from two libraries by Versilian Studios, both CC0 (public domain: free for any use, also
commercial, no credit needed; their LICENSE files are checked out next to them):

  VCSL         https://github.com/sgossner/VCSL          piano, vibraphone, marimba, kalimba, glockenspiel
  VSCO 2 CE    https://github.com/sgossner/VSCO-2-CE     string sections, contrabass, harp

Only the folders named in sampler.INSTRUMENTS are fetched, at the commits in REPOS: a shallow, sparse git checkout
(git 2.25 or newer), so running it again later with more instruments adds just those.
"""
import argparse
import ast
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get("SHORTS_KIT_SAMPLES") or os.path.join(HERE, "samples")
REPOS = dict(        # each library at a fixed commit, so everyone gets the same files (and tuning.json fits them)
    vcsl=("https://github.com/sgossner/VCSL.git", "c1ea7bcc3c7309650ab0da9d15c9cd1fbc4a4c7e"),
    vsco2=("https://github.com/sgossner/VSCO-2-CE.git", "440300901dfe9275fd84e0b7763af1f8443ae62e"))
USED = ("vibes marimba kalimba glock harp violins violins_pizz violins_spic violas violas_pizz violas_spic celli "
        "celli_pizz celli_spic bass bass_pizz").split()        # what score.PARTS plays


def instruments():
    """sampler.INSTRUMENTS without importing numpy: {name: folder under ROOT}."""
    tree = ast.parse(open(os.path.join(HERE, "sampler.py"), encoding="utf8").read())
    space = {}      # runs only sampler.py's own top-level assignments, so this works before numpy is installed
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) in ("VCSL", "VSCO", "INSTRUMENTS") or
                                                isinstance(t, ast.Tuple) for t in node.targets):
            exec(compile(ast.Module([node], []), "sampler.py", "exec"), space)
    return {name: spec[0] for name, spec in space["INSTRUMENTS"].items()}


def git(*args, cwd=None):
    subprocess.run(["git", *args], cwd=cwd, check=True)


def fetch(repo, folders):
    """Check out `folders` (paths inside the repo) of one library, keeping what is already there."""
    url, commit = REPOS[repo]
    dest = os.path.join(ROOT, repo)
    if not os.path.isdir(os.path.join(dest, ".git")):
        os.makedirs(ROOT, exist_ok=True)
        git("clone", "--depth", "1", "--filter=blob:none", "--sparse", "--no-checkout", url, dest)
    if subprocess.run(["git", "cat-file", "-e", commit + "^{commit}"], cwd=dest, capture_output=True).returncode:
        git("fetch", "--depth", "1", "origin", commit, cwd=dest)
    git("checkout", "-q", "--detach", commit, cwd=dest)
    have = subprocess.run(["git", "sparse-checkout", "list"], cwd=dest, capture_output=True, text=True).stdout.split("\n")
    want = sorted({f for f in have if f.strip()} | set(folders))
    git("sparse-checkout", "set", *want, cwd=dest)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("names", nargs="*", help="instruments of sampler.INSTRUMENTS")
    ap.add_argument("--all", action="store_true", help="every instrument of sampler.INSTRUMENTS")
    a = ap.parse_args()
    known = instruments()
    names = list(known) if a.all else a.names or USED
    unknown = [n for n in names if n not in known]
    if unknown:
        raise SystemExit("unknown instrument %s; known: %s" % (", ".join(unknown), ", ".join(known)))
    by_repo = {}
    for name in names:
        repo, _, folder = known[name].partition("/")
        by_repo.setdefault(repo, []).append(folder)
    for repo, folders in by_repo.items():
        print("%s: %s" % (repo, ", ".join(folders)))
        fetch(repo, folders)
    print("samples in %s" % ROOT)


if __name__ == "__main__":
    main()
