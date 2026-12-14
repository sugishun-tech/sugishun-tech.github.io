"""Assemble UHD by chapter pairs, or as one continuous movie."""
from assemble import assemble
from inspect_media import probe
from score import *
import sys, time
div=[0,14,26,44,54]
def volumes():
    for i,(lo,hi) in enumerate(zip(div,div[1:]),1):
        while not all(Path(f'uhd/{j:02}.mp4').is_file()for j in range(lo,hi)):time.sleep(4)
        out=f'../Inversion-Garden-UHD-{i}.mp4'
        if not Path(out).exists():assemble('uhd',out,lo,hi)
        probe(out,lo,hi,3840,False)
if __name__=='__main__':volumes()
