import argparse,json,os,time
from pathlib import Path


def main():
    os.environ['HF_HUB_DISABLE_IMPLICIT_TOKEN']='1'
    parser=argparse.ArgumentParser(description='Qwen3-8B 4-bit + 30M head for Apple Silicon')
    sub=parser.add_subparsers(dest='command',required=True)
    p=sub.add_parser('prepare-encoder');p.add_argument('--output',required=True)
    p=sub.add_parser('fetch-public');p.add_argument('--output',required=True);p.add_argument('--model',help='Named bundle; defaults to the pinned release.json default');p.add_argument('--revision',default='main')
    p=sub.add_parser('fetch-base-head');p.add_argument('--token-file',required=True);p.add_argument('--output',required=True)
    p=sub.add_parser('import-head');p.add_argument('weights');p.add_argument('--output',required=True);p.add_argument('--head-dtype',choices=['float32','float16'],default='float32')
    p=sub.add_parser('import-checkpoint');p.add_argument('run_directory');p.add_argument('--output',required=True);p.add_argument('--head-dtype',choices=['float32','float16'],default='float32')
    p=sub.add_parser('fetch-checkpoint');p.add_argument('--token-file',required=True);p.add_argument('--prefix',required=True);p.add_argument('--output',required=True);p.add_argument('--head-dtype',choices=['float32','float16'],default='float32')
    for command in ['predict','serve','benchmark']:
        p=sub.add_parser(command);p.add_argument('--encoder',required=True);p.add_argument('--bundle',required=True)
        p.add_argument('--batch-size',type=int,default=8);p.add_argument('--token-budget',type=int,default=2048);p.add_argument('--cache-size',type=int,default=2048)
        p.add_argument('--prefix-mode',choices=['off','on','auto'],default='auto')
        p.add_argument('--suffix-batch-size',type=int,default=1,help='Opt-in prefix suffix batching; compare 1/2/4/8 on the target Mac')
        if command=='serve':p.add_argument('--bundles-dir',required=True);p.add_argument('--host',default='127.0.0.1');p.add_argument('--port',type=int,default=8765)
        else:p.add_argument('--request',required=True,help='JSON file, or - for stdin')
        if command=='benchmark':p.add_argument('--repeats',type=int,default=7);p.add_argument('--output')
    args=parser.parse_args()
    if args.command=='fetch-public':
        from .public_hub import fetch_public_bundle
        print(json.dumps(fetch_public_bundle(args.output,args.model,args.revision),indent=2));return
    if args.command=='prepare-encoder':
        from .setup_model import prepare_encoder
        print(prepare_encoder(args.output));return
    if args.command=='fetch-base-head':
        from .setup_model import fetch_base_head
        print(fetch_base_head(args.token_file,args.output));return
    if args.command=='fetch-checkpoint':
        from .setup_model import fetch_checkpoint
        print(fetch_checkpoint(args.token_file,args.prefix,args.output,head_dtype=args.head_dtype));return
    if args.command in ['import-head','import-checkpoint']:
        from .bundles import export_bundle,import_checkpoint
        result=(export_bundle(args.weights,args.output,head_dtype=args.head_dtype) if args.command=='import-head' else import_checkpoint(args.run_directory,args.output,head_dtype=args.head_dtype))
        print(result);return
    from .engine import Engine
    load_started=time.perf_counter()
    engine=Engine.load(args.encoder,args.bundle,batch_size=args.batch_size,token_budget=args.token_budget,cache_size=args.cache_size,prefix_mode=args.prefix_mode,suffix_batch_size=args.suffix_batch_size)
    load_finished=time.perf_counter()
    if args.command=='serve':
        from .server import serve
        serve(engine,args.bundles_dir,args.host,args.port);return
    import sys
    request=json.load(sys.stdin) if args.request=='-' else json.loads(Path(args.request).read_text())
    if args.command=='benchmark':
        from .benchmark import benchmark
        result=benchmark(engine,request,args.repeats)
        result['model_load_ms']=(load_finished-load_started)*1000
    else:result=engine.predict(request.get('context',''),request['questions'])
    text=json.dumps(result,indent=2,allow_nan=False)
    if getattr(args,'output',None):Path(args.output).write_text(text+'\n')
    print(text)


if __name__=='__main__':main()
