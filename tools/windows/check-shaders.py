"""Link a local catalog via both GL paths without launching the game."""
import ctypes as c
from pathlib import Path
import runpy
import sys
import time

cat = runpy.run_path(str(Path(__file__).with_name('shader-catalog.py')))
folder = cat['STORE'] / cat['name'](sys.argv[1]) / 'shadercache' / cat['TITLE']
gl, user, gdi = map(c.WinDLL, ('opengl32', 'user32', 'gdi32'))
ptr, integer, string = c.c_void_p, c.c_int, c.c_char_p


def call(fn, result, *args):
    fn.restype = result
    fn.argtypes = [type(arg) for arg in args]
    return fn(*args)


def proc(name, result, *types):
    address = call(gl.wglGetProcAddress, ptr, string(name.encode()))
    if address in (None, 1, 2, 3, ptr(-1).value):
        raise RuntimeError(name)
    return c.WINFUNCTYPE(result, *types)(address)


def check():
    profile = tuple(call(gl.glGetString, string, integer(k)) for k in (0x1F01, 0x1F02))
    print(profile)
    create = proc('glCreateProgram', integer)
    delete = proc('glDeleteProgram', None, integer)
    restore = proc('glProgramBinary', None, integer, integer, string, integer)
    shader = proc('glCreateShader', integer, integer)
    source = proc('glShaderSource', None, integer, integer, ptr, ptr)
    compile_gl = proc('glCompileShader', None, integer)
    attach = proc('glAttachShader', None, integer, integer)
    release = proc('glDeleteShader', None, integer)
    link = proc('glLinkProgram', None, integer)
    status = proc('glGetProgramiv', None, integer, integer, ptr)
    items = list(cat['records'](folder, cat['fixed_vertex']()))
    if not items:
        raise RuntimeError('Empty catalog')
    for mode in ('binary', 'source'):
        times = []
        for key, (_, vs, fs) in items:
            if mode == 'binary':
                hit = cat['binary'](folder, key)
                if not hit or hit[1] != profile:
                    continue
                data = hit[0].read_bytes()[cat['BINARY'].size:]
            start = time.perf_counter_ns()
            p = create()
            try:
                if mode == 'binary':
                    restore(p, hit[2], data, len(data))
                else:
                    for kind, body in ((0x8B31, vs), (0x8B30, fs)):
                        s = shader(kind)
                        source(s, 1, c.byref(string(cat['GLSL'] + body)), None)
                        compile_gl(s)
                        attach(p, s)
                        release(s)
                    link(p)
                ok = integer()
                status(p, 0x8B82, c.byref(ok))
                if not ok.value:
                    raise RuntimeError(f'{mode} failed {key:016X}')
                times.append((time.perf_counter_ns() - start) / 1e6)
            finally:
                delete(p)
        print(f'{mode}: {len(times)}/{len(items)} linked, {sum(times):.2f} ms, max {max(times, default=0):.2f} ms')


win = ptr(call(user.CreateWindowExW, ptr, integer(), c.c_wchar_p('STATIC'), ptr(),
               integer(0x80000000), integer(), integer(), integer(32), integer(32),
               ptr(), ptr(), ptr(), ptr()))
dc = ctx = core = ptr()
try:
    if not win:
        raise c.WinError()
    dc = ptr(call(user.GetDC, ptr, win))
    pfd = (c.c_ubyte * 40)()
    pfd[0], pfd[2], pfd[4], pfd[9], pfd[23] = 40, 1, 36, 32, 24
    fmt = call(gdi.ChoosePixelFormat, integer, dc, pfd)
    if not fmt or not call(gdi.SetPixelFormat, integer, dc, integer(fmt), pfd):
        raise c.WinError()
    ctx = ptr(call(gl.wglCreateContext, ptr, dc))
    if not ctx or not call(gl.wglMakeCurrent, integer, dc, ctx):
        raise c.WinError()
    attrs = (integer * 7)(0x2091, 3, 0x2092, 3, 0x9126, 1, 0)
    core = ptr(proc('wglCreateContextAttribsARB', ptr, ptr, ptr, ptr)(dc, None, attrs))
    if not core or not gl.wglMakeCurrent(dc, core):
        raise c.WinError()
    check()
finally:
    call(gl.wglMakeCurrent, integer, ptr(), ptr())
    for context in (core, ctx):
        if context:
            call(gl.wglDeleteContext, integer, context)
    if dc:
        call(user.ReleaseDC, integer, win, dc)
    if win:
        call(user.DestroyWindow, integer, win)
