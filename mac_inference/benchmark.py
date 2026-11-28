"""Run on the target Mac: cold embedding, context cached, and all cached latency."""
import platform,statistics,time,resource
import mlx.core as mx
from .engine import decision_texts


def benchmark(engine,request,repeats=7):
    if repeats<1:raise ValueError('repeats must be positive')
    context=request.get('context','');questions=request['questions']
    # Warm kernels/model separately; loading and first-run compilation are excluded.
    engine.predict(context,questions)
    measurements={name:[] for name in ['uncached_embeddings','context_embeddings_cached','prefix_only_cached','all_embeddings_and_projections_cached']}
    counters={name:[] for name in measurements}
    for phase,runs in measurements.items():
        for _ in range(repeats):
            engine.clear_cache()
            if phase=='context_embeddings_cached':
                with engine.lock:
                    texts=list(dict.fromkeys(decision_texts(context,q.get('question',''),q['choices'],engine.manifest['layout'])[0] for q in questions))
                    for text,value in engine.encoder.encode_many(texts).items():engine._remember(engine.embeddings,text,value)
            elif phase in {'prefix_only_cached','all_embeddings_and_projections_cached'}:
                engine.predict(context,questions)
                if phase=='prefix_only_cached':
                    # Keep KV/token caches, remove embeddings/projections so the
                    # timed request really must encode suffixes again.
                    with engine.lock:engine.embeddings.clear();engine.projections.clear()
            start=time.perf_counter();result=engine.predict(context,questions);runs.append((time.perf_counter()-start)*1000);counters[phase].append(result['cache'])
    output={}
    for phase,runs in measurements.items():
        ordered=sorted(runs);position=.95*(len(runs)-1);low=int(position);high=min(low+1,len(runs)-1)
        stats=counters[phase]
        output[phase]=dict(median_ms=statistics.median(runs),p95_ms=ordered[low]+(position-low)*(ordered[high]-ordered[low]),runs_ms=runs,cache=stats[-1],cache_runs=stats,fully_cached=all(s['embedding_misses']==0 and s['projection_misses']==0 for s in stats),prefix_reused=all(s['prefix_hits']>0 for s in stats))
    return dict(platform=platform.platform(),machine=platform.machine(),metal_available=mx.metal.is_available(),model=engine.info(),repeats=repeats,load_and_kernel_warmup_excluded=True,cached_results_include_API_and_head_work=True,mlx_peak_allocated_bytes=mx.get_peak_memory(),mlx_active_allocated_bytes=mx.get_active_memory(),process_peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if platform.system()=='Darwin' else 1024),latency=output)
