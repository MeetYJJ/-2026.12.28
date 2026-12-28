#!/usr/bin/python3
"""Use the exact frozen prefix reconstitution and offline candidate evaluator."""
from pathlib import Path
d=Path(__file__).resolve().parent
v=(d.parent/'snapshot/poses.cpp').read_text()
key='    // Freezing ends here.'
assert v.count(key)==1 and v.count('int main(){')==1
(d/'grid.cpp').write_text(v.split(key)[0]+(d/'grid_suffix.inc').read_text()+'int main(){'+v.split('int main(){')[1])

