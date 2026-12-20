"""Fetch opinions from the Caselaw Access Project into a local data directory.

Layout of the data directory:
  cache/      files exactly as downloaded, under their path at the source
  opinions/   <opinion id>.txt, one stored text per opinion, written once
  manifest.json   {opinion id: {path, sha256, cites}} for every stored opinion
"""

import hashlib
import json
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

from exhibit.citations import find_candidates

SOURCE = "https://static.case.law"
USER_AGENT = "corpus-fetch/0.1"
PAUSE = 0.25  # seconds before every request


def http_get(url):
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    for wait in (PAUSE, 10, 60):
        time.sleep(wait)
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return response.read()
        except urllib.error.HTTPError:
            raise  # the source answered: asking again will not change it
        except OSError as error:  # a dropped connection or a timeout: wait longer and ask again
            dropped = error
    raise dropped


def cached(data_dir, source_path, get=None):
    """Return the local copy of a file at the source, downloading it only if it is absent."""
    local = Path(data_dir) / "cache" / source_path.lstrip("/")
    if not local.exists():
        if get is None:
            raise SystemExit(f"{local} is missing: run `exhibit fetch` first")
        body = get(SOURCE + source_path)
        local.parent.mkdir(parents=True, exist_ok=True)
        partial = local.with_name(local.name + ".part")
        partial.write_bytes(body)
        partial.rename(local)  # an interrupted download never leaves a file that looks complete
    return local


def source_file(case_path, kind):
    """Where the source keeps the JSON or HTML of the opinion at a `case_paths` entry."""
    reporter, volume, name = case_path.strip("/").split("/")
    return f"/{reporter}/{volume}/{'cases' if kind == 'json' else 'html'}/{name}.{kind}"


def source_opinion(data_dir, case_path, get=None):
    """The opinion at a `case_paths` entry, as the source publishes it."""
    return json.loads(cached(data_dir, source_file(case_path, "json"), get).read_bytes())


def citing_opinions(data_dir, volumes, get=None):
    """Yield every federal court of appeals opinion in F.3d volumes first to last."""
    for volume in range(volumes[0], volumes[1] + 1):
        with zipfile.ZipFile(cached(data_dir, f"/f3d/{volume}.zip", get)) as archive:
            for name in sorted(archive.namelist()):
                if name.startswith("json/"):
                    opinion = json.loads(archive.read(name))
                    if opinion["court"]["name"].startswith("United States Court of Appeals"):
                        yield opinion


def stored_text(opinion):
    """The one text every offset refers to: the majority, concurrences and dissents joined in order."""
    return "\n".join(part["text"] for part in opinion["casebody"]["opinions"])


def opinion_id(manifest, opinion, case_path):
    """The id `opinion` is stored under, or None if it is not stored.

    The source gives one opinion a different case id under each parallel
    reporter, so a file is also the same opinion as a stored one when they
    share a citation and come from different reporter volumes. (Two files
    in one volume that share a citation are different opinions that start
    on the same page.)
    """
    if str(opinion["id"]) in manifest:
        return str(opinion["id"])
    cites = {citation["cite"] for citation in opinion["citations"]}
    volume = case_path.rsplit("/", 1)[0]
    for stored_id, entry in manifest.items():
        if entry["path"].rsplit("/", 1)[0] != volume and not cites.isdisjoint(entry["cites"]):
            return stored_id
    return None


def fetch(data_dir, manifest_path, volumes=None, get=http_get):
    """Download what is missing, verify every opinion in the manifest, return the number of downloads.

    With `volumes`, first adds to the manifest every opinion that mining
    those F.3d volumes needs. Without, fetches exactly the opinions the
    manifest lists.
    """
    data_dir, manifest_path = Path(data_dir), Path(manifest_path)
    downloads = []

    def counted(url):
        downloads.append(url)
        return get(url)

    if not volumes and not manifest_path.exists():
        raise SystemExit(f"no manifest at {manifest_path}: pass --volumes or an existing --manifest")
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    if volumes:
        case_paths = set()
        for citing in citing_opinions(data_dir, volumes, counted):
            for candidate in find_candidates(citing):
                case_paths.update(candidate["case_paths"])
        for case_path in sorted(case_paths):
            opinion = source_opinion(data_dir, case_path, counted)
            cached(data_dir, source_file(case_path, "html"), counted)  # page labels, for the pin cite check
            if opinion_id(manifest, opinion, case_path) is None:
                manifest[str(opinion["id"])] = {
                    "path": case_path,
                    "sha256": hashlib.sha256(stored_text(opinion).encode()).hexdigest(),
                    "cites": [citation["cite"] for citation in opinion["citations"]],
                }
        manifest_path.write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n")

    (data_dir / "opinions").mkdir(parents=True, exist_ok=True)
    for stored_id, entry in manifest.items():
        stored = data_dir / "opinions" / f"{stored_id}.txt"
        if stored.exists():
            text = stored.read_bytes()
        else:
            text = stored_text(source_opinion(data_dir, entry["path"], counted)).encode()
        if hashlib.sha256(text).hexdigest() != entry["sha256"]:
            raise SystemExit(
                f"checksum mismatch for opinion {stored_id} ({entry['path']}): "
                f"the text for {stored} does not match the sha256 in {manifest_path}"
            )
        if not stored.exists():
            stored.write_bytes(text)
    return len(downloads)


def run_fetch(args):
    manifest_path = args.manifest or args.data_dir / "manifest.json"
    downloads = fetch(args.data_dir, manifest_path, args.volumes)
    opinions = len(json.loads(manifest_path.read_text()))
    print(f"downloaded {downloads} files; verified {opinions} opinions against {manifest_path}")
