import os
def get_ram(pid):
    try:
        with open(f"/proc/{pid}/statm", "r") as f:
            pages = int(f.read().split()[1])
            return pages * os.sysconf("SC_PAGE_SIZE") // (1024 * 1024)
    except:
        return 0
print(get_ram(os.getpid()))
