#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Check the SLOOP 2.8.5 NOTES display, its native step data and TATER's dial feedback in fm1-live."""
import argparse
import csv
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from itertools import groupby
from pathlib import Path
import shutil
import sys

from PIL import Image, ImageDraw, ImageFont
from five_step_emulator import CLOCK_OUT, guide, save_screen, state_at
from hello_emulator import ACTIONS, END, SAMPLE_MS, play, seeded, validate_trace
from hello_song_emulator import make_fixture
from host_backup_emulator import Session, requests_for_reads
from tater_song import BK_LIST, list_objects, read_object, write_object
from usb_emulator import run_shot, sysex, u21

FIT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(FIT / 'firmware/tools'))
from gen_font import FONTS, PAD, render_bdf


@lru_cache(maxsize=1)
def glyphs():
    h, rows = render_bdf(FONTS / 'ter-u16b.bdf', 1, 32, 126)
    return {chr(i): tuple(bool(pixels[y*width+x+PAD]) for y in range(h) for x in range(advance))
            for i, (advance, width, pixels) in enumerate(rows, 32)}


def glyph(screen, x, y):
    """Read one 8×16 Terminus glyph from SLOOP's native display, independent of the guide protocol."""
    cell = screen.crop((x, y, x+8, y+16)).convert('RGB')
    background = cell.getpixel((0, 0))
    mask = tuple(rgb != background for rgb in cell.getdata())
    return next((ch for ch, shape in glyphs().items() if shape == mask), None)


def note_display(screen):
    char = glyph(screen, 4, 44)
    return int(char) if char and char.isdigit() else None


def pitch_display(screen):
    return ''.join(glyph(screen, x, 44) or '?' for x in (64,72))


def prefs(emulator, firmware, flash, folder, advance):
    """Set the real MENU > SEQ > STEP ADVANCE setting via stock editor object 10 and reboot."""
    session = Session(emulator, firmware, flash, folder)
    def read(label):
        listing = session.send(label+'-list', [(BK_LIST,b'')])[0]
        description = list_objects(lambda *_: listing)[10]
        reqs = list(requests_for_reads(10, description[0]))
        replies = session.send(label+'-get', [(BK_LIST,b''), *reqs])[1:]
        replay = dict(zip(reqs,replies))
        return read_object(lambda cmd,args: replay[(cmd,args)], 10, description)
    old = read('before')
    assert len(old) == 40, 'the test seed must contain the native non-default clock setting'
    new = bytearray(old)
    new[35] = new[35] & ~64 if advance else new[35] | 64
    requests = []
    def plan(cmd, args):
        requests.append((cmd,args))
        return args[:2] + b'\0'
    write_object(plan, 10, new)
    replies = session.send('set', requests, settle=1000)
    replay = dict(zip(requests,replies))
    write_object(lambda cmd,args: replay[(cmd,args)], 10, new)
    assert read('reboot') == new


def events(actions):
    points = []
    for t, key in actions:
        if key.startswith('e'):
            points.append((t, key))
        else:
            points.extend(((t,key),(t+95,key+'^')))
    return ','.join(f'{t}:{k}' for t,k in sorted(points))


def write_step(box, pitches):
    return sysex(30, (0, box-1, len(pitches), *pitches, *(0 for _ in range(4-len(pitches))),
                      0 if pitches else 2, 0, 100))


def pitches_at(shot, t, box):
    rows = shot.replies(30, t, t+15)
    assert len(rows) == 1 and rows[0][:2] == bytes((0,box-1)), (t, box, rows, shot.log)
    data = rows[0]
    return tuple(data[3:3+data[2]]) if data[7] == 0 else ()


def stock(emulator, firmware, output):
    seed = make_fixture(emulator, firmware, output/'marker-song')
    rows = ['step_advance\tframe\tNOTE\tPITCH\tbox1\tbox2\tbox4']
    for advance in (False, True):
        arm = 'on' if advance else 'off'
        base = output/arm
        base.mkdir(parents=True)
        flash = base/'prefs.bin'
        shutil.copyfile(seed, flash)
        prefs(emulator,firmware,flash,base/'set-pref',advance)
        actions = [(2700,'SEQ'),(3150,'A3')]
        usb = [(2000,sysex(27,(0,))), (2090,write_step(1,())), (2180,write_step(2,(60,64))),
               (2270,write_step(3,())),(2360,write_step(4,())), (2450,write_step(5,()))]
        turns = [(3420,'e2:+1')] if not advance else []
        turns += [(3740,'e2:+1'),(4080,'e2:+1'),(4420,'e2:+1'),(4760,'e2:+1'),(5100,'e2:-1'), (5400,'A3')]
        actions.extend(turns)
        expected = [(3000,'empty',1,'--'),(3300,'released',1 if not advance else 2,'A1' if not advance else 'C4'),
                    (3600,'chord-first',2,'C4'),(3950,'chord-second',2,'E4'),(4300,'left',3,'--'),
                    (4630,'full',4,'--'),(4970,'right',5,'--'),(5310,'return',4,'--'),
                    (5620,'written',4 if not advance else 5,'A1' if not advance else '--')]
        def sample(entry):
            ms, label, target, pitch = entry
            run = base/label
            run.mkdir()
            scratch = run/'flash.bin'
            shutil.copyfile(flash,scratch)
            reads = [(ms-100+i*15, sysex(30,(0,box-1))) for i,box in enumerate((1,2,4))]
            shot = run_shot(emulator,firmware,run,duration=ms,flash=scratch,
                            keys=events(actions), usb=[*usb,*reads])
            png = base/(label+'.png')
            save_screen(shot,png)
            with Image.open(png) as im:
                got, actual_pitch = note_display(im),pitch_display(im)
            assert (got,actual_pitch) == (target,pitch), (arm,label,target,pitch,got,actual_pitch,png)
            notes = tuple(pitches_at(shot,t,b) for (t,_),b in zip(reads,(1,2,4)))
            assert notes == ((() if label=='empty' else (33,)),(60,64),((33,) if label=='written' else ())), (arm,label,notes)
            return '\t'.join(map(str,(arm,label,got,actual_pitch,*notes)))
        with ThreadPoolExecutor(max_workers=3) as pool:
            rows.extend(pool.map(sample,expected))
    (output/'stock.tsv').write_text('\n'.join(rows)+'\n')


def prepare(emulator, firmware, pack, output, evidence):
    installed = seeded(emulator,firmware,pack,output/'seed')
    samples = list(range(2080,END-60,SAMPLE_MS))
    usb = [CLOCK_OUT,*[(t,guide(1)) for t in samples],(42000,guide(1))]
    shot = play(emulator,firmware,installed,output,'hello-and-next',duration=42200,
                usb=usb,actions=(*ACTIONS,(40200,'OCTUP')))
    trace_path = output/'hello-and-next'/'states.tsv'
    validate_trace(shot,samples,trace_path)
    with trace_path.open() as stream, (evidence/'hello-prerequisite.tsv').open('w') as report:
        print('lesson\tview\tstep\tfirst_sample_ms\tlast_sample_ms',file=report)
        rows = csv.DictReader(stream,delimiter='\t')
        for key, group in groupby(rows, key=lambda row:(row['lesson'],row['view'],row['step'])):
            samples_seen = list(group)
            print(*key,samples_seen[0]['time_ms'],samples_seen[-1]['time_ms'],sep='\t',file=report)
    next_lesson = state_at(shot,42000)
    assert (next_lesson.lesson,next_lesson.step) == (2,2), next_lesson
    # Replace the practice loop with distinguishing personal projects via stock editor commands.
    # The remembered lesson number was set by the completion screen's real [OCT+] button.
    marker = make_fixture(emulator,firmware,output/'resume-with-markers',seed=shot.log.parent/'flash.bin')
    base = output/'prefs'
    base.mkdir()
    def one(arm):
        flash = base/(arm+'.bin')
        shutil.copyfile(marker,flash)
        prefs(emulator,firmware,flash,base/arm,arm=='on')
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(one,('on','off')))
    print('Packed Hello and the real Next lesson button verified. Both dial preference seeds are ready.',flush=True)


def local_plan(advance, chord):
    actions = [(2400,'OCTUP'), (3650,'e2:+1'), (4200,'SEQ'), (4700,'A3'),
               (5500,'HOME'), (5750,'e2:+1'), (6100,'SEQ')]
    if not advance:
        actions.append((6500,'e2:+1'))
    if chord:
        actions.append((6880,'e2:+1'))  # Stock visits the second pitch at this same box.
    actions.extend([(7280,'e2:+1'),(7740,'e2:+1'),(8980,'e2:+1'),(9420,'e2:+1'),
                    (9820,'e2:-1'),(10280,'e2:-1'),(10800,'A3')])
    if advance:
        actions.append((11500,'e2:-1'))
    actions.extend([(11900,'e2:-1'),(12300,'e2:-1')])
    return actions


def local_points():
    # Wait long enough for a stabilized hardware frame, including the pulsing light's dark phase.
    return [(3550,'setup'),(3920,'wrong-initial'),(4550,'box-one'),(5100,'first-written'),
            (5980,'wrong-page'),(6380,'reentered'),(6740,'chord-first'),(7130,'chord-second'),
            (7560,'left'),(7940,'full'),(8050,'hold-a'),(8165,'hold-b'),(8300,'hold-c'),
            (8420,'hold-d'),(8530,'hold-e'),(8690,'hold-f'),(8840,'hold-g'),
            (9250,'right'),(9660,'farther'),(10090,'back-right'),(10600,'return'),
            (11200,'written'),(12190,'numeric'),(12700,'done')]


def panel_run(emulator, firmware, seed, directory, duration, actions, usb=(), *, cable=True, timed=True):
    directory.mkdir(parents=True)
    flash = directory/'flash.bin'
    shutil.copyfile(seed, flash)
    return run_shot(emulator,firmware,directory,duration=duration,flash=flash,keys=events(actions),
                    usb=usb,cable=cable,timed_lcd=timed)


def read_frame(im, empty):
    # The guide inverts both ink and paper within each filled column. Compare the entire
    # column to the actual empty-frame capture, including the strokes of the control name.
    row = [im.crop((x,8,x+1,22)).tobytes() != empty.crop((x,8,x+1,22)).tobytes()
           for x in range(11,95)]
    columns = sum(row)
    if columns in (0,84):
        return ('empty' if not columns else 'full'), columns
    if row == [True]*columns + [False]*(84-columns):
        return 'left', columns
    if row == [False]*(84-columns) + [True]*columns:
        return 'right', columns
    raise AssertionError(f'non-contiguous dial fill: {row}')


def local(emulator, firmware, output, arm, evidence):
    advance = arm == 'on'
    seed = output/'prefs'/(arm+'.bin')
    base = output/('local-'+arm)
    base.mkdir(parents=True)
    evidence.mkdir(exist_ok=True,parents=True)
    actions = local_plan(advance,True)
    points = local_points()
    chords = [(5200,write_step(2,(60,64)))]
    states = [(ms-175, guide(1)) for ms,_ in points]
    def trace(label,extra):
        return panel_run(emulator,firmware,seed,base/label,12900,actions,[*chords,*states,*extra],timed=False)
    first = trace('read-revisions',[])
    observations = []
    expected_steps = {'setup':2,'wrong-initial':2,'box-one':3,'written':5,'numeric':5,'done':0}
    for ms, label in points:
        state = state_at(first,ms-175)
        assert (state.lesson,state.step) == (2,expected_steps.get(label,4)), (arm,label,ms,state,first.log)
        if state.step:
            observations.append((ms-150,guide(15,u21(state.revision))))
        observations.extend((ms-125+i*15,sysex(30,(0,box-1))) for i,box in enumerate((1,2,4)))
    observed = trace('observed',observations)
    # No computer, no injected chord, no observer. All actions include the same wrong-page detour and overshoot.
    unplugged = panel_run(emulator,firmware,seed,base/'unplugged',12900,local_plan(advance,False),cable=False)
    assert not unplugged.messages
    assert save_screen(unplugged,base/'unplugged.png') == save_screen(observed,base/'observed.png')
    check_exit(emulator,firmware,output,arm,evidence)
    def snapshot(point):
        ms, label = point
        shot = panel_run(emulator,firmware,seed,base/label,ms,actions,[entry for entry in chords if entry[0]<ms])
        png = base/(label+'.png')
        save_screen(shot,png)
        if label == 'setup':
            shutil.copyfile(shot.log.parent/'flash.bin',base/'setup-flash.bin')
        return shot, png
    with ThreadPoolExecutor(max_workers=3) as pool:
        captures = list(pool.map(snapshot,points))
    empty_frame = Image.open(base/'wrong-page.png').convert('RGB')
    rows = []
    for (ms,label),(shot,png) in zip(points,captures):
        state = state_at(first,ms-175)
        assert observed.replies(78,ms-175,ms-150) == first.replies(78,ms-175,ms-150)
        notes = [pitches_at(observed,ms-125+i*15,box) for i,box in enumerate((1,2,4))]
        with Image.open(png) as im:
            value, pitch = note_display(im), pitch_display(im)
            side, width = read_frame(im,empty_frame) if state.step==4 else ('-', None)
        page = dial = mask = None
        if state.step:
            (answer,) = observed.replies(78,ms-150,ms-125)
            assert answer[:5] == bytes((15,0,*u21(state.revision))), (arm,label,answer)
            page, dial = answer[5:7]
            mask = sum(b<<(7*i) for i,b in enumerate(answer[7:10]))
            assert page == int(label not in ('setup','wrong-initial','wrong-page')), (label,page)
            if page:
                assert dial == value, (arm,label,dial,value,png)
                assert (mask & 11) == sum(bit for bit,ns in zip((1,2,8),notes) if ns), (label,mask,notes)
            else:
                assert (dial,mask) == (127,0), (arm,label,dial,mask)
        assert bool(notes[0]) == (ms >= 5100) and bool(notes[2]) == (ms >= 11200), (label,notes)
        assert notes[1] == ((60,64) if ms > 5200 else ()), (label,notes)
        if notes[0]:
            assert notes[0] == (33,), (arm,label,notes)
        if notes[2]:
            assert notes[2] == (33,), (arm,label,notes)
        rows.append(dict(ms=ms,label=label,step=state.step,page=page,dial=dial,mask=mask,value=value,pitch=pitch,
                         side=side,width=width,led=shot.leds.get(18,0),stock=shot.leds.get(11,0),notes=notes))
    table = {row['label']:row for row in rows}
    for label, direction, note in [('left','left',3),('full','full',4),('right','right',5),('back-right','right',5),('return','full',4)]:
        row = table[label]
        assert (row['side'],row['value']) == (direction,note), (arm,label,row)
    assert table['farther']['width'] < table['right']['width'] == table['back-right']['width']
    assert table['left']['width'] == table['right']['width'] < 84
    assert table['wrong-page']['width'] == 0
    for label,pitch in [('chord-first','C4'),('chord-second','E4')]:
        assert (table[label]['value'],table[label]['pitch']) == (2,pitch), (arm,label,table[label])
    assert table['chord-first']['width'] == table['chord-second']['width']
    assert table['written']['value'] == (5 if advance else 4) and table['numeric']['value'] == 3
    target_lights = [r['led'] for r in rows if r['label'].startswith('hold-')]
    assert max(target_lights)>0.05 and min(target_lights)==0, (arm,target_lights)
    assert all(not table[label]['led'] for label in ('wrong-page','left','right','farther','back-right')), (arm,rows)
    assert all(table[label]['stock']>0.02 for label in ('left','full','right','return')), (arm,rows)
    header = ('ms','label','step','page','dial','mask','value','pitch','side','width','led','stock','notes')
    result = '\t'.join(header)+'\n'+'\n'.join('\t'.join(str(row[k]) for k in header) for row in rows)+'\n'
    (evidence/('local-'+arm+'.tsv')).write_text(result)
    from note_dial_setup_check import check_setup
    check_setup(seed,base/'setup-flash.bin',advance)
    if not advance:
        sheet(base, evidence/'overview.png')
    print(f'Local dial walkthrough passed, STEP ADVANCE {arm}.',flush=True)


def check_exit(emulator,firmware,output,arm,evidence):
    # Expose the native screen immediately after numeric-only completion so its digit can be read.
    seed, base = output/'prefs'/(arm+'.bin'), output/('local-'+arm)
    actions = [*local_plan(arm=='on',False),(13100,'OCTDN')]
    shot = panel_run(emulator,firmware,seed,base/'finished-on-stock',13650,actions,cable=False)
    image = base/'finished-on-stock.png'
    save_screen(shot,image)
    with Image.open(image) as im:
        assert (note_display(im), pitch_display(im)) == (2,'--'), image
    if arm == 'off':
        shutil.copyfile(image,evidence/'stock-after.png')


def sheet(base, path):
    """Keep each captured 240×240 screen intact and place the native observations underneath."""
    cells = [('left','Approach from the left','NOTE 3. Box 4 is empty.'),
             ('full','Reach the target','NOTE 4. The guide waits for a note.'),
             ('right','Pass the target','NOTE 5. The fill moves to the right.'),
             ('farther','Turn one step farther','NOTE 6. The right fill shrinks.'),
             ('return','Return to the target','NOTE 4. The frame fills again.'),
             ('written','Play the third white key','PITCH A1. The final instruction appears.')]
    canvas = Image.new('RGB',(788,650),'#f6f4ef')
    draw = ImageDraw.Draw(canvas)
    title, caption = ImageFont.load_default(size=17), ImageFont.load_default(size=12)
    for j,(label,description,note) in enumerate(cells):
        x,y = 16 + (j%3)*258, 15 + (j//3)*319
        with Image.open(base/(label+'.png')) as source:
            canvas.paste(source,(x,y))
        draw.text((x,y+248),description,font=title,fill='#192522')
        draw.text((x,y+276),note,font=caption,fill='#334740')
    canvas.save(path)


def continuations(emulator, firmware, output, evidence):
    """Produce true mixed and held-only notes using the stock NOTES LEN dial, then write a fresh note."""
    seed = output/'prefs/off.bin'
    folder = output/'continuations'
    actions = [(2400,'OCTUP'),(4200,'SEQ'),(4700,'A3'),(5750,'e4:+3')]
    # On a polyphonic track, LEN can carry box 1 under a later melody. See stock seq.c span_set().
    setup = [(5220,sysex(3,(0,37,0,64))), (5400,write_step(3,(64,)))]
    queries = [(6200+i*30,sysex(30,(0,i))) for i in range(4)]
    setup.extend([*queries,(6460,guide(1)),(6700,sysex(27,(1,))), (7120,sysex(27,(0,))),
                  (7480,write_step(4,(33,))),(7790,guide(1))])
    first = panel_run(emulator,firmware,seed,folder/'state',8100,actions,setup,timed=False)
    state = state_at(first,6460)
    assert (state.lesson,state.step) == (2,4), (state,first.log)
    shot = panel_run(emulator,firmware,seed,folder/'observed',8100,actions,
                     [*setup,(6570,guide(15,u21(state.revision))),
                      (6950,guide(15,u21(state.revision)))],timed=False)
    shot.expect_reply(3,(0,37,0,64),5220,5400)
    records = [shot.replies(30,t,t+20)[0] for t,_ in queries]
    assert [(r[2],r[7],r[8]) for r in records] == [(1,0,0),(0,1,0),(2,0,16),(1,0,8)], records
    reply = shot.replies(78,6570,6600)[0]
    assert reply == bytes((15,0,*u21(state.revision),1,1,*u21(5))), reply
    assert shot.replies(78,6950,7000)[0] == bytes((15,0,*u21(state.revision),1,127,*u21(5)))
    assert state_at(shot,7790).step == 5, shot.log
    with (evidence/'continuations.tsv').open('w') as f:
        print('box\tpitches\tstock time\tstock flags\tcounts as a note start',file=f)
        for i,r in enumerate(records):
            print(i+1,tuple(r[3:3+r[2]]),r[7],r[8],bool(reply[7] & (1<<i)),sep='\t',file=f)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation',choices=('stock','prepare','local','continuations'))
    for name in ('emulator','firmware','output'):
        parser.add_argument(name,type=Path)
    parser.add_argument('--pack',type=Path)
    parser.add_argument('--arm',choices=('off','on'))
    parser.add_argument('--evidence',type=Path,default=Path('port/evidence/note-dial'))
    args = parser.parse_args()
    args.evidence.mkdir(exist_ok=True,parents=True)
    if args.operation == 'prepare':
        prepare(args.emulator,args.firmware,args.pack,args.output,args.evidence)
    elif args.operation == 'continuations':
        continuations(args.emulator,args.firmware,args.output,args.evidence)
    elif args.operation == 'local':
        local(args.emulator,args.firmware,args.output,args.arm,args.evidence)
    else:
        stock(args.emulator,args.firmware,args.output)
