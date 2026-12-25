"""Stable per-part colors; bright red is reserved for collision feedback."""
import colorsys
PALETTE=('#65A9FF','#FFD166','#54CDA2','#B69BFF','#52D7E8','#E4A1CD','#A3DC65','#FFA466','#7E8CFF','#C9C46A')
COLLISION='#FF3030'

def part_color(i):
    if i < len(PALETTE): return PALETTE[i]
    # Golden-ratio hue progression within the non-red spectrum.
    hue=(40+285*((i-len(PALETTE)+.37)*.61803398875%1))/360
    r,g,b=colorsys.hsv_to_rgb(hue,.54,.91)
    return '#%02X%02X%02X'%tuple(round(255*x) for x in (r,g,b))
