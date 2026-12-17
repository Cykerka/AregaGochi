"""Use the documented IVirtualDesktopManager interface on our own HWND only."""
def follow_foreground():
    import ctypes as c
    import uuid
    import pygame
    own=pygame.display.get_wm_info().get("window")
    user=c.windll.user32
    user.GetForegroundWindow.restype=c.c_void_p
    foreground=user.GetForegroundWindow()
    if not own or not foreground or own==foreground:
        return
    ole=c.windll.ole32
    result=ole.CoInitializeEx(None,2)
    if result not in (0,1,-2147417850):
        return
    manager=c.c_void_p()
    guid=lambda s:c.create_string_buffer(uuid.UUID(s).bytes_le)
    try:
        if ole.CoCreateInstance(guid("aa509086-5ca9-4c25-8f95-589d3c07b48a"),None,1,
                                guid("a5cd92ff-29be-454c-8d04-d82879fb3f1b"),c.byref(manager)):
            return
        table=c.cast(manager,c.POINTER(c.POINTER(c.c_void_p))).contents
        on_current=c.c_int()
        method=lambda i,*args:c.WINFUNCTYPE(c.c_long,c.c_void_p,*args)(table[i])
        if method(3,c.c_void_p,c.POINTER(c.c_int))(manager,own,c.byref(on_current)) or on_current.value:
            return
        desktop=c.create_string_buffer(16)
        if method(4,c.c_void_p,c.c_void_p)(manager,foreground,desktop)==0:
            method(5,c.c_void_p,c.c_void_p)(manager,own,desktop)
    finally:
        if manager:
            table=c.cast(manager,c.POINTER(c.POINTER(c.c_void_p))).contents
            c.WINFUNCTYPE(c.c_ulong,c.c_void_p)(table[2])(manager)
        if result in (0,1):
            ole.CoUninitialize()
