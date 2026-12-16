"""Measure uncached formalization, then prediction and realization for a complete multi-turn panel."""
from time import perf_counter as clock
start=clock()
import argparse
import csv
import json
import resource
import zipfile
from pathlib import Path
import numpy as np
import torch
from wirevm.converse import Chat,read_turns,DEVICE
from wirevm import reading

ap=argparse.ArgumentParser()
ap.add_argument('bundle',type=Path)
args=ap.parse_args()
def sync():
    if DEVICE=='cuda':
        torch.cuda.synchronize()
    return clock()

def benchmark():
    with Path(__file__).with_name('sessions.csv').open() as f:
        tests=list(csv.DictReader(f))
    report=dict(device=DEVICE,threads=torch.get_num_threads(),torch=torch.__version__,
                bundle=args.bundle.name,bytes=args.bundle.stat().st_size)
    with zipfile.ZipFile(args.bundle) as src:
        report['components']={i.filename:i.file_size for i in src.infolist()}
    t=sync()
    bot=Chat(args.bundle)
    report['load_s']=round(sync()-t,3)
    report['total_start_s']=round(sync()-start,3)
    report['parameters']={k:sum(x.numel() for x in m.parameters()) for k,m in
        [('predictor',bot.net),('utterance',bot.codec.meaning.net),('decodeNL',bot.realize)]}
    report['literal_matrix_bytes']=bot.decoder.matrix.nbytes
    report['book_bytes']=bot.codec.book.nbytes
    if DEVICE=='cuda':
        report['gpu_loaded_bytes']=torch.cuda.memory_allocated()
    t=clock()
    read_turns([tests[0]['user']])
    report['single_uncached_reader_s']=round(clock()-t,3)
    t=clock()
    turns=read_turns([x['user'] for x in tests])
    report['batch_remaining_reader_s']=round(clock()-t,3)
    t=sync()
    bot.respond(turns[0])
    report['first_response_ms']=round((sync()-t)*1000,2)
    times=[]
    wires=words=0
    for x,turn in zip(tests,turns,strict=True):
        if x['turn']=='1':
            bot.reset()
        t=sync()
        reply=bot.respond(turn)
        times.append(sync()-t)
        wires+=reply['wires']
        words+=len(reply['text'].split())
    report.update(turns=len(times),wires=wires,words=words,seconds=round(sum(times),3),
                  median_ms=round(np.median(times)*1000,2),p95_ms=round(np.percentile(times,95)*1000,2),
                  process_max_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    if DEVICE=='cuda':
        report['gpu_peak_bytes']=torch.cuda.max_memory_allocated()
    return report


print(json.dumps(benchmark(),indent=2))
