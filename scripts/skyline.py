"""Render CEDDDD's skyline from the same anonymous calendar a visitor sees."""

from datetime import date, timedelta
from html.parser import HTMLParser
from itertools import groupby
from pathlib import Path
import re
from string import Template
from urllib.request import Request, urlopen
from xml.etree import ElementTree


ROOT = Path(__file__).resolve().parents[1]
URL = 'https://github.com/users/acct1cedric1/contributions'


class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.days = {}
        self.heading = ''
        self.in_heading = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'h2' and attrs.get('id') == 'js-contribution-activity-description':
            self.in_heading = True
        if 'data-date' in attrs and 'data-level' in attrs:
            day = date.fromisoformat(attrs['data-date'])
            self.days[day] = int(attrs['data-level']) > 0

    def handle_data(self, data):
        if self.in_heading:
            self.heading += data

    def handle_endtag(self, tag):
        if tag == 'h2':
            self.in_heading = False

    def stats(self):
        # Tooltips can cap a single day at "100+". Use the displayed total.
        total = re.search(r'([\d,]+)\s+contributions?\b', self.heading)
        dates = sorted(self.days)
        if not total or not 365 <= len(dates) <= 371 or (dates[-1] - dates[0]).days != len(dates) - 1:
            raise ValueError('Incomplete GitHub calendar. Keeping the previous skyline.')
        activity = [self.days[d] for d in dates]
        streak = max((sum(run) for active, run in groupby(activity) if active), default=0)
        # Keep the most recent 20 complete weeks, Monday through Sunday.
        sunday = dates[-1] - timedelta(days=dates[-1].isoweekday())
        monday = sunday - timedelta(days=139)
        weeks = []
        for i in range(20):
            start = monday + timedelta(weeks=i)
            weeks.append(sum(self.days[start + timedelta(days=j)] for j in range(7)))
        return dict(total=total[1], active=sum(activity), streak=streak,
                    updated=dates[-1].strftime('%b %d, %Y'), weeks=weeks)


def buildings(weeks):
    # One row of bright windows per active day. Roof furniture is decorative.
    for i, days in enumerate(weeks):
        x = 24 + i * 46
        roof = 326 - 14 * days
        yield f'<g transform="translate({x} {roof})">'
        yield f'<title>Week {i + 1} · {days} active days</title>'
        if i % 4 == 1:
            yield '<path fill="#201839" d="M6 0v-8h16v8M10-8v-14h2v14"/>'
            yield '<rect class="light" x="9" y="-23" width="4" height="4" fill="#ff879b"/>'
        elif i % 3 == 0:
            yield '<path fill="#25193c" d="M19 0v-6h15v6"/>'
        yield f'<rect width="38" height="{days * 14 + 4}" fill="#171331"/>'
        yield f'<path fill="#37204f" d="M32 0h6v{days * 14 + 4}h-6z"/>'
        yield '<path fill="#a462a0" d="M0 0h38v2H0z"/>'
        for j in range(days):
            yield f'<use href="#floor" y="{j * 14 + 5}" fill="url(#glass)"/>'
        yield '</g>'


def render(total, active, streak, updated, weeks):
    template = Template((ROOT / 'scripts' / 'sky.svg.in').read_text(encoding='utf-8'))
    # Keep longer numbers clear of the heart even on narrow screens.
    fit = 'textLength="158" lengthAdjust="spacingAndGlyphs"' if len(total) >= 5 else ''
    svg = template.substitute(
        total=total, active=active, streak=streak, updated=updated, fit=fit,
        towers='\n    '.join(buildings(weeks)), frog_y=326 - 14 * weeks[16] - 36,
    )
    ElementTree.fromstring(svg)
    return svg


if __name__ == '__main__':
    calendar = Calendar()
    request = Request(URL, headers={'Accept-Language': 'en', 'User-Agent': 'CEDDDD-Skyline'})
    with urlopen(request, timeout=30) as response:
        calendar.feed(response.read().decode('utf-8'))
    stats = calendar.stats()
    artwork = render(**stats)
    (ROOT / 'assets' / 'activity.svg').write_text(artwork, encoding='utf-8', newline='\n')
    print(stats)
