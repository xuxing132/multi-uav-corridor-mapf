"""Optional high-resolution paper figures; requires Pillow (core experiments do not)."""
import csv
import statistics as st
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

from narrow_corridor_experiment import make_case, SIZE

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / 'final_paper_cvpr2026'
OUT.mkdir(exist_ok=True)


def font(size, bold=False):
    name = 'arialbd.ttf' if bold else 'arial.ttf'
    try:
        return ImageFont.truetype(name, size)
    except OSError:
        return ImageFont.load_default()


def corridor():
    blocked, starts, goals, _ = make_case(20271000, 1, 8)
    cell, left, top = 24, 115, 65
    image = Image.new('RGB', (1000, 950), 'white')
    draw = ImageDraw.Draw(image)
    draw.text((left, 14), 'One-cell crossing instance (seed 20271000)',
              fill='#1c2d43', font=font(30, True))
    for y in range(SIZE):
        for x in range(SIZE):
            xy = (left + x * cell, top + y * cell,
                  left + (x + 1) * cell, top + (y + 1) * cell)
            draw.rectangle(xy, fill='#24384c' if (x, y) in blocked else '#f5f7fa',
                           outline='#d7dee6', width=1)
    colors = ['#c34837', '#cf762b', '#b29421', '#5d9940',
              '#278b92', '#2b68ad', '#7655a5', '#aa4e8a']
    for i, (start, goal) in enumerate(zip(starts, goals)):
        sx, sy = start
        gx, gy = goal
        center = (left + sx * cell + cell // 2, top + sy * cell + cell // 2)
        draw.ellipse((center[0]-9, center[1]-9, center[0]+9, center[1]+9),
                     fill=colors[i], outline='white', width=2)
        draw.text((center[0]-4, center[1]-7), str(i+1), fill='white', font=font(14, True))
        rect = (left + gx*cell + 4, top + gy*cell + 4,
                left + (gx+1)*cell - 4, top + (gy+1)*cell - 4)
        draw.rectangle(rect, fill=colors[i], outline='white', width=2)
    draw.ellipse((left, 860, left+22, 882), fill=colors[0])
    draw.text((left+32, 855), 'circle: start', fill='#1c2d43', font=font(23))
    draw.rectangle((left+245, 860, left+267, 882), fill=colors[0])
    draw.text((left+278, 855), 'square: goal', fill='#1c2d43', font=font(23))
    draw.text((left+520, 855), 'colors: agent IDs', fill='#1c2d43', font=font(23))
    image.save(OUT / 'corridor_example.png', optimize=True)


def heatmap():
    cells = {}
    for filename in ('agent_scaling_holdout.csv', 'final_holdout_corridor.csv'):
        with (HERE / filename).open(newline='', encoding='utf-8') as stream:
            for row in csv.DictReader(stream):
                if row['method'] == 'CBS':
                    key = int(row['agents']), int(row['width'])
                    cells.setdefault(key, {})[row['seed']] = int(row['success'])
    if len(cells) != 9 or any(len(seeds) != 20 for seeds in cells.values()):
        raise ValueError('Expected nine CBS conditions with 20 distinct seeds each')
    counts = {key: sum(seeds.values()) for key, seeds in cells.items()}
    image = Image.new('RGB', (1250, 650), 'white')
    draw = ImageDraw.Draw(image)
    draw.text((70, 25), 'CBS completion within two seconds',
              fill='#1c2d43', font=font(43, True))
    draw.text((70, 100), 'Each cell: successful instances out of 20',
              fill='#4b5c6b', font=font(28))
    xs = [240, 555, 870]
    ys = [180, 315, 450]
    for j, width in enumerate((1, 2, 3)):
        draw.text((xs[j]+65, 135), f'width {width}', fill='#1c2d43', font=font(28, True))
    for i, agents in enumerate((4, 6, 8)):
        draw.text((65, ys[i]+42), f'{agents} agents', fill='#1c2d43', font=font(27, True))
        for j, width in enumerate((1, 2, 3)):
            count = counts[agents, width]
            t = count / 20
            fill = (int(204-118*t), int(72+93*t), int(65+112*t))
            rect = (xs[j], ys[i], xs[j]+270, ys[i]+105)
            draw.rounded_rectangle(rect, radius=15, fill=fill)
            label = f'{count}/20'
            box = draw.textbbox((0, 0), label, font=font(46, True))
            draw.text((xs[j]+(270-box[2])/2, ys[i]+(105-box[3])/2-4),
                      label, fill='white', font=font(46, True))
    draw.text((240, 592), '4/6-agent rows: later extension; 8-agent row: original holdout',
              fill='#4b5c6b', font=font(24))
    image.save(OUT / 'cbs_completion_matrix.png', optimize=True)


def budget_curve():
    with (HERE / 'cbs_budget_sensitivity.csv').open(newline='', encoding='utf-8') as stream:
        rows = list(csv.DictReader(stream))
    image = Image.new('RGB', (1000, 620), 'white')
    draw = ImageDraw.Draw(image)
    draw.text((65, 20), 'CBS completion by time limit', fill='#1c2d43', font=font(38, True))
    left, right, top, bottom = 125, 890, 105, 510
    draw.line((left, top, left, bottom, right, bottom), fill='#42566a', width=3)
    for count in (0, 2, 4, 6, 8, 10):
        y = bottom - count * (bottom-top)/10
        draw.line((left, y, right, y), fill='#e2e7ed', width=2)
        draw.text((70, y-15), str(count), fill='#42566a', font=font(23))
    budgets = (0.25, 0.5, 1.0, 2.0)
    xs = [left + i*(right-left)/3 for i in range(4)]
    for x, budget in zip(xs, budgets):
        draw.text((x-22, bottom+14), f'{budget:g}s', fill='#42566a', font=font(23))
    colors = {1: '#bf4a45', 2: '#c18428', 3: '#298d8f'}
    for width in (1, 2, 3):
        counts = [sum(int(r['width']) == width and
                      float(r['budget_seconds']) == budget and r['success'] == '1'
                      for r in rows) for budget in budgets]
        points = [(x, bottom - count*(bottom-top)/10) for x, count in zip(xs, counts)]
        draw.line(points, fill=colors[width], width=7, joint='curve')
        for x, y in points:
            draw.ellipse((x-9, y-9, x+9, y+9), fill=colors[width], outline='white', width=2)
        draw.text((right+15, points[-1][1]-15), f'w={width}', fill=colors[width],
                  font=font(24, True))
    draw.text((125, 565), 'Ten eight-agent instances per width; post-hoc diagnostic',
              fill='#586b7b', font=font(22))
    image.save(OUT / 'cbs_budget_curve.png', optimize=True)


def restart_curve():
    with (HERE / 'restart_budget_curve.csv').open(newline='', encoding='utf-8') as stream:
        rows = list(csv.DictReader(stream))
    image = Image.new('RGB', (1500, 660), 'white')
    draw = ImageDraw.Draw(image)
    draw.text((45, 20), 'Best mean SOC after nested random-priority attempts',
              fill='#1c2d43', font=font(38, True))
    settings = ((1, 190, 210), (2, 174, 182), (3, 164, 172))
    for panel, (width, minimum, maximum) in enumerate(settings):
        left = 85 + panel*490
        right, top, bottom = left+370, 145, 540
        draw.text((left+95, 90), f'width {width}', fill='#1c2d43', font=font(30, True))
        draw.line((left, top, left, bottom, right, bottom), fill='#42566a', width=3)
        for value in (minimum, (minimum+maximum)//2, maximum):
            y = bottom - (value-minimum)/(maximum-minimum)*(bottom-top)
            draw.line((left, y, right, y), fill='#e2e7ed', width=2)
            draw.text((left-58, y-13), str(value), fill='#42566a', font=font(22))
        points = []
        for i, attempts in enumerate((1, 2, 5, 10)):
            group = [r for r in rows if int(r['width']) == width
                     and int(r['restart_budget']) == attempts]
            mean_soc = st.mean(int(r['best_soc']) for r in group)
            x = left + i*(right-left)/3
            y = bottom - (mean_soc-minimum)/(maximum-minimum)*(bottom-top)
            points.append((x, y))
            draw.text((x-12, bottom+14), str(attempts), fill='#42566a', font=font(22))
            draw.text((x+12 if i == 0 else x-32, y-43), f'{mean_soc:.2f}',
                      fill='#236f89', font=font(19, True))
        draw.line(points, fill='#236f89', width=6, joint='curve')
        for x, y in points:
            draw.ellipse((x-8, y-8, x+8, y+8), fill='#236f89', outline='white', width=2)
    draw.text((45, 595), 'Attempts per instance (1, 2, 5, 10); each panel has its own labeled SOC scale',
              fill='#586b7b', font=font(22))
    image.save(OUT / 'restart_budget_curve.png', optimize=True)


if __name__ == '__main__':
    corridor()
    heatmap()
    budget_curve()
    restart_curve()
    print(OUT / 'corridor_example.png')
    print(OUT / 'cbs_completion_matrix.png')
    print(OUT / 'cbs_budget_curve.png')
    print(OUT / 'restart_budget_curve.png')
