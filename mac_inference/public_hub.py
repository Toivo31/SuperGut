"""Fetch a sealed public Project CALM bundle without private credentials."""
import json
import re
import shutil
import tempfile
from pathlib import Path

from .bundles import read_bundle

PUBLIC_REPO = 'Toivo31/Project-CALM'


def fetch_public_bundle(output, model=None, revision='main', repo_id=PUBLIC_REPO):
    from huggingface_hub import HfApi, hf_hub_download

    if model is not None and (not isinstance(model,str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*', model)):
        raise ValueError('Invalid public model name')
    output = Path(output)
    if output.exists():
        raise FileExistsError('Use a new immutable bundle directory: ' + str(output))
    # Resolve mutable branches once, then fetch every artifact at that exact commit.
    commit = HfApi(token=False).model_info(repo_id, revision=revision).sha
    if model is None:
        release = hf_hub_download(repo_id, 'release.json', revision=commit, token=False)
        model = json.loads(Path(release).read_text())['default']
        if not isinstance(model,str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*', model):
            raise ValueError('Invalid default model in public release')
    prefix = 'bundles/' + model + '/'
    source = hf_hub_download(repo_id, prefix + 'bundle.json', revision=commit, token=False)
    manifest = json.loads(Path(source).read_text())
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.calm-download-', dir=output.parent) as temp:
        staging = Path(temp) / 'bundle'
        staging.mkdir()
        shutil.copyfile(source, staging / 'bundle.json')
        for spec in [manifest['head'], manifest.get('adapter')]:
            if spec is None:
                continue
            name = spec['file']
            if not isinstance(name, str) or Path(name).name != name or name in {'.', '..'}:
                raise ValueError('Unsafe public artifact name')
            source = hf_hub_download(repo_id, prefix + name, revision=commit, token=False)
            shutil.copyfile(source, staging / name)
        verified = read_bundle(staging)
        # Destination appears only once the entire paired download verifies.
        if output.exists():
            raise FileExistsError(str(output))
        staging.rename(output)
    return dict(directory=str(output), repo=repo_id, revision=commit,model=model,
                bundle_id=verified['bundle_id'])
