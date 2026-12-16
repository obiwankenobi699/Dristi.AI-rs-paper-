"""Validate local CAVIAR pairs and prepare frame-preserving replay inputs."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import xml.etree.ElementTree as ET


def digest(path):
    with path.open('rb') as f:
        return sha256(f.read()).hexdigest()


def frame_count(path):
    stream = json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-select_streams', 'v:0', '-count_frames',
        '-show_entries', 'stream=avg_frame_rate,r_frame_rate,nb_read_frames',
        '-of', 'json', str(path)]))['streams'][0]
    if any(stream[key] != '25/1' for key in ['avg_frame_rate', 'r_frame_rate']):
        raise ValueError('Expected constant 25 fps')
    return int(stream['nb_read_frames'])


def labels(path, n, roles):
    # One-based and zero-based conventions are accepted only for complete sequences.
    frames = ET.parse(path).getroot().findall('frame')
    numbers = [int(f.attrib['number']) for f in frames]
    if len(numbers) != n or numbers[0] not in (0, 1) or numbers != list(range(numbers[0], numbers[0]+n)):
        raise ValueError('XML frame numbering does not match decoded video')
    tracks = defaultdict(list)
    spans = []
    previous = {}
    excluded = 0
    for i, frame in enumerate(frames):
        for obj in frame.findall('objectlist/object'):
            obj_id = obj.attrib['id']
            hypotheses = obj.findall('hypothesislist/hypothesis')
            if len(hypotheses) != 1:
                excluded += 1
                continue
            h = hypotheses[0]
            movement = h.findtext('movement', '').strip()
            if h.findtext('role', '').strip() not in roles or not movement or movement.lower() in ('unknown', 'undefined'):
                excluded += 1
                continue
            if tracks[obj_id] and tracks[obj_id][-1] == i:
                raise ValueError('Repeated object in one frame')
            tracks[obj_id].append(i)
            last = previous.get(obj_id)
            if last and last[1] == movement and last[3] == i:
                last[3] += 1
            else:
                previous[obj_id] = [obj_id, movement, i, i + 1]
                spans.append(previous[obj_id])
    if not spans:
        raise ValueError('No unambiguous movement labels for reviewed person roles')
    return dict(frame_origin=numbers[0], excluded_objects=excluded, intervals=spans)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pairs', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    config = json.loads(args.pairs.read_text())
    root = args.pairs.resolve().parent
    args.output.mkdir(parents=True, exist_ok=False)
    media = args.output / 'media'
    media.mkdir()
    manifest = dict(source='EC Funded CAVIAR project/IST 2001 37540',
                    url='https://homepages.inf.ed.ac.uk/rbf/CAVIARDATA1/',
                    roles=config['roles'], excluded=config['excluded'], clips={})
    for pair in config['pairs']:
        name = pair['name']
        if not re.fullmatch(r'[a-zA-Z0-9_-]+', name):
            raise ValueError('Invalid clip identifier')
        group = re.sub(r'(cor|front)$', '', name)
        video, xml = root / pair['video'], root / pair['xml']
        count = frame_count(video)
        annotation = labels(xml, count, config['roles'])
        out = media / (name + '.mp4')
        subprocess.run(['ffmpeg', '-v', 'error', '-xerror', '-n', '-i', str(video),
                        '-map', '0:v:0', '-an', '-fps_mode', 'passthrough',
                        '-c:v', 'libx264', '-qp', '0', '-g', '25', str(out)], check=True)
        if frame_count(out) != count:
            raise ValueError('Frame count changed during conversion')
        key = digest(out)
        if key in manifest['clips']:
            raise ValueError('Duplicate replay video')
        manifest['clips'][key] = dict(name=out.name, group=group, frames=count,
                                      video_sha256=digest(video), xml_sha256=digest(xml),
                                      source=pair['source'], **annotation)
    if not manifest['clips']:
        raise ValueError('No recordings provided')
    (args.output / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')


if __name__ == '__main__':
    main()
