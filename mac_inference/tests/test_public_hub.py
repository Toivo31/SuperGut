import hashlib
import json
from pathlib import Path
import types
import pytest
from mac_inference.bundles import canonical, BASE, BASE_REVISION
from mac_inference.public_hub import fetch_public_bundle


def test_public_fetch_pins_entire_pair_and_rejects_corruption(tmp_path, monkeypatch):
    import huggingface_hub
    source=tmp_path/'source';source.mkdir();head=source/'head.safetensors';head.write_bytes(b'fixture-head')
    manifest=dict(schema_version=1,base=BASE,base_revision=BASE_REVISION,
                  layout='CQ|A',max_tokens=2048,adapter=None,
                  head=dict(file=head.name,sha256=hashlib.sha256(head.read_bytes()).hexdigest(),config=dict(embedding_dim=4096)))
    manifest['bundle_id']=hashlib.sha256(canonical(manifest)).hexdigest()
    (source/'bundle.json').write_text(json.dumps(manifest));calls=[]
    class API:
        def __init__(self,token):assert token is False
        def model_info(self,repo_id,revision):assert revision=='main';return types.SimpleNamespace(sha='resolved-commit')
    def download(repo_id,filename,revision,token):
        assert revision=='resolved-commit' and token is False
        calls.append(filename);return str(source/Path(filename).name)
    monkeypatch.setattr(huggingface_hub,'HfApi',API);monkeypatch.setattr(huggingface_hub,'hf_hub_download',download)
    result=fetch_public_bundle(tmp_path/'valid',model='base-30m')
    assert result['revision']=='resolved-commit' and len(calls)==2
    head.write_bytes(b'corrupt')
    with pytest.raises(ValueError,match='checksum'):
        fetch_public_bundle(tmp_path/'invalid',model='base-30m')
    assert not (tmp_path/'invalid').exists()
    with pytest.raises(FileExistsError):fetch_public_bundle(tmp_path/'valid')
    # A new release default works without changing runtime source or mixing refs.
    head.write_bytes(b'fixture-head')
    (source/'release.json').write_text(json.dumps(dict(default='new-paired-model')))
    result=fetch_public_bundle(tmp_path/'latest')
    assert result['model']=='new-paired-model' and calls[-3:]==[
        'release.json','bundles/new-paired-model/bundle.json','bundles/new-paired-model/head.safetensors']
    (source/'release.json').write_text(json.dumps(dict(default='../escaping')))
    with pytest.raises(ValueError,match='Invalid default'):fetch_public_bundle(tmp_path/'escaping')
