"""One GLSL transformation shared by the runtime generator and offline cache."""
ANCHOR = '  p.xy *= u_xf.xy;'
CLAMP = '  if (p.w > 0.0 && u_xf.w > 0.0) p.z = clamp(p.z, u_vp.w, u_xf.w);'


def convert(source):
    if source.count(ANCHOR) != 1 or CLAMP in source:
        raise ValueError('Unexpected vertex generator')
    return source.replace(ANCHOR, ANCHOR + '\n' + CLAMP)


def generator(source):
    literal = '"' + ANCHOR + r'\n"'
    if source.count(literal) != 1:
        raise ValueError('Unexpected vertex source literal')
    return source.replace(literal, literal + '\n               "' + CLAMP + r'\n"')
