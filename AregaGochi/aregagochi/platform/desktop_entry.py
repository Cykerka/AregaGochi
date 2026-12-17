"""Quote paths for freedesktop.org desktop entries. This is not shell syntax."""


def path_value(path):
    path = str(path)
    if "\n" in path or "\r" in path:
        raise ValueError("Путь к приложению содержит перенос строки")
    return path.replace("\\", "\\\\")


def exec_arg(arg):
    # Escape within the double quotes first, then for the key-value parser.
    arg = str(arg)
    for char in ('\\', '"', '`', '$'):
        arg = arg.replace(char, '\\' + char)
    return '"' + path_value(arg).replace('%', '%%') + '"'
