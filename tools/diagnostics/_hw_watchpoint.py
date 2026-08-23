"""
Minimal Windows hardware (debug-register) write-watchpoint helper.

Attaches as a real debugger to a target process, sets a hardware write
breakpoint on one address on every existing thread, and reports the RIP
(instruction pointer) of whichever thread hits it first.

Read-only w.r.t. the target's memory contents - only debug registers are
touched, no code bytes are modified anywhere.
"""
import ctypes
import ctypes.wintypes as wintypes
import time

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

TH32CS_SNAPTHREAD = 0x00000004
THREAD_ALL_ACCESS = 0x1FFFFF
INFINITE = 0xFFFFFFFF

CONTEXT_AMD64 = 0x00100000
CONTEXT_CONTROL = CONTEXT_AMD64 | 0x1
CONTEXT_INTEGER = CONTEXT_AMD64 | 0x2
CONTEXT_DEBUG_REGISTERS = CONTEXT_AMD64 | 0x10

DBG_CONTINUE = 0x00010002
DBG_EXCEPTION_NOT_HANDLED = 0x80010001

EXCEPTION_DEBUG_EVENT = 1
CREATE_THREAD_DEBUG_EVENT = 2
CREATE_PROCESS_DEBUG_EVENT = 3
EXIT_THREAD_DEBUG_EVENT = 4
EXIT_PROCESS_DEBUG_EVENT = 5
LOAD_DLL_DEBUG_EVENT = 6
UNLOAD_DLL_DEBUG_EVENT = 7
OUTPUT_DEBUG_STRING_EVENT = 8
RIP_EVENT = 9

EXCEPTION_SINGLE_STEP = 0x80000004


class THREADENTRY32(ctypes.Structure):
    _fields_ = [
        ("dwSize", wintypes.DWORD),
        ("cntUsage", wintypes.DWORD),
        ("th32ThreadID", wintypes.DWORD),
        ("th32OwnerProcessID", wintypes.DWORD),
        ("tpBasePri", ctypes.c_long),
        ("tpDeltaPri", ctypes.c_long),
        ("dwFlags", wintypes.DWORD),
    ]


class CONTEXT(ctypes.Structure):
    # Only the header fields up to Rip are modeled precisely; the (large)
    # floating point / vector tail is represented as opaque padding sized to
    # match the real x64 CONTEXT struct (1232 bytes total), which we never
    # read/write directly - we only ever pass CONTEXT_CONTROL or
    # CONTEXT_DEBUG_REGISTERS as ContextFlags, so the OS only touches the
    # fields covered by those flags.
    _fields_ = [
        ("P1Home", ctypes.c_uint64),
        ("P2Home", ctypes.c_uint64),
        ("P3Home", ctypes.c_uint64),
        ("P4Home", ctypes.c_uint64),
        ("P5Home", ctypes.c_uint64),
        ("P6Home", ctypes.c_uint64),
        ("ContextFlags", wintypes.DWORD),
        ("MxCsr", wintypes.DWORD),
        ("SegCs", wintypes.WORD),
        ("SegDs", wintypes.WORD),
        ("SegEs", wintypes.WORD),
        ("SegFs", wintypes.WORD),
        ("SegGs", wintypes.WORD),
        ("SegSs", wintypes.WORD),
        ("EFlags", wintypes.DWORD),
        ("Dr0", ctypes.c_uint64),
        ("Dr1", ctypes.c_uint64),
        ("Dr2", ctypes.c_uint64),
        ("Dr3", ctypes.c_uint64),
        ("Dr6", ctypes.c_uint64),
        ("Dr7", ctypes.c_uint64),
        ("Rax", ctypes.c_uint64),
        ("Rcx", ctypes.c_uint64),
        ("Rdx", ctypes.c_uint64),
        ("Rbx", ctypes.c_uint64),
        ("Rsp", ctypes.c_uint64),
        ("Rbp", ctypes.c_uint64),
        ("Rsi", ctypes.c_uint64),
        ("Rdi", ctypes.c_uint64),
        ("R8", ctypes.c_uint64),
        ("R9", ctypes.c_uint64),
        ("R10", ctypes.c_uint64),
        ("R11", ctypes.c_uint64),
        ("R12", ctypes.c_uint64),
        ("R13", ctypes.c_uint64),
        ("R14", ctypes.c_uint64),
        ("R15", ctypes.c_uint64),
        ("Rip", ctypes.c_uint64),
        ("_tail", ctypes.c_byte * (1232 - 256)),
    ]


assert ctypes.sizeof(CONTEXT) == 1232, ctypes.sizeof(CONTEXT)


class EXCEPTION_RECORD(ctypes.Structure):
    pass


EXCEPTION_RECORD._fields_ = [
    ("ExceptionCode", wintypes.DWORD),
    ("ExceptionFlags", wintypes.DWORD),
    ("ExceptionRecord", ctypes.POINTER(EXCEPTION_RECORD)),
    ("ExceptionAddress", ctypes.c_void_p),
    ("NumberParameters", wintypes.DWORD),
    ("ExceptionInformation", ctypes.c_uint64 * 15),
]


class EXCEPTION_DEBUG_INFO(ctypes.Structure):
    _fields_ = [
        ("ExceptionRecord", EXCEPTION_RECORD),
        ("dwFirstChance", wintypes.DWORD),
    ]


class DEBUG_EVENT_UNION(ctypes.Union):
    _fields_ = [
        ("Exception", EXCEPTION_DEBUG_INFO),
        ("_pad", ctypes.c_byte * 160),
    ]


class DEBUG_EVENT(ctypes.Structure):
    _fields_ = [
        ("dwDebugEventCode", wintypes.DWORD),
        ("dwProcessId", wintypes.DWORD),
        ("dwThreadId", wintypes.DWORD),
        ("u", DEBUG_EVENT_UNION),
    ]


kernel32.DebugActiveProcess.argtypes = [wintypes.DWORD]
kernel32.DebugActiveProcess.restype = wintypes.BOOL
kernel32.DebugActiveProcessStop.argtypes = [wintypes.DWORD]
kernel32.DebugActiveProcessStop.restype = wintypes.BOOL
kernel32.DebugSetProcessKillOnExit.argtypes = [wintypes.BOOL]
kernel32.DebugSetProcessKillOnExit.restype = wintypes.BOOL
kernel32.WaitForDebugEvent.argtypes = [ctypes.POINTER(DEBUG_EVENT), wintypes.DWORD]
kernel32.WaitForDebugEvent.restype = wintypes.BOOL
kernel32.ContinueDebugEvent.argtypes = [wintypes.DWORD, wintypes.DWORD, wintypes.DWORD]
kernel32.ContinueDebugEvent.restype = wintypes.BOOL
kernel32.OpenThread.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
kernel32.OpenThread.restype = wintypes.HANDLE
kernel32.SuspendThread.argtypes = [wintypes.HANDLE]
kernel32.SuspendThread.restype = wintypes.DWORD
kernel32.ResumeThread.argtypes = [wintypes.HANDLE]
kernel32.ResumeThread.restype = wintypes.DWORD
kernel32.GetThreadContext.argtypes = [wintypes.HANDLE, ctypes.POINTER(CONTEXT)]
kernel32.GetThreadContext.restype = wintypes.BOOL
kernel32.SetThreadContext.argtypes = [wintypes.HANDLE, ctypes.POINTER(CONTEXT)]
kernel32.SetThreadContext.restype = wintypes.BOOL
kernel32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
kernel32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
kernel32.Thread32First.argtypes = [wintypes.HANDLE, ctypes.POINTER(THREADENTRY32)]
kernel32.Thread32First.restype = wintypes.BOOL
kernel32.Thread32Next.argtypes = [wintypes.HANDLE, ctypes.POINTER(THREADENTRY32)]
kernel32.Thread32Next.restype = wintypes.BOOL
kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
kernel32.CloseHandle.restype = wintypes.BOOL
kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
kernel32.OpenProcess.restype = wintypes.HANDLE
kernel32.ReadProcessMemory.argtypes = [wintypes.HANDLE, wintypes.LPCVOID, wintypes.LPVOID, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
kernel32.ReadProcessMemory.restype = wintypes.BOOL

PROCESS_VM_READ = 0x0010
PROCESS_QUERY_INFORMATION = 0x0400


def _list_thread_ids(pid: int):
    snap = kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPTHREAD, 0)
    if snap == wintypes.HANDLE(-1).value or snap == 0:
        raise ctypes.WinError(ctypes.get_last_error())

    ids = []
    te = THREADENTRY32()
    te.dwSize = ctypes.sizeof(THREADENTRY32)
    ok = kernel32.Thread32First(snap, ctypes.byref(te))
    while ok:
        if te.th32OwnerProcessID == pid:
            ids.append(te.th32ThreadID)
        ok = kernel32.Thread32Next(snap, ctypes.byref(te))
    kernel32.CloseHandle(snap)
    return ids


# DR7 condition field values
COND_EXECUTE = 0b00
COND_WRITE = 0b01
COND_READWRITE = 0b11
# DR7 length field values (LEN_8 is x64-only)
LEN_1 = 0b00
LEN_2 = 0b01
LEN_8 = 0b10
LEN_4 = 0b11


def _set_hw_breakpoint_on_thread(tid: int, address: int, enable: bool, condition=COND_WRITE, length=LEN_4):
    h = kernel32.OpenThread(THREAD_ALL_ACCESS, False, tid)
    if not h:
        return False

    try:
        ctx = CONTEXT()
        ctx.ContextFlags = CONTEXT_DEBUG_REGISTERS
        if not kernel32.GetThreadContext(h, ctypes.byref(ctx)):
            return False

        if enable:
            ctx.Dr0 = address
            # L0=1 (bit0), condition (bits16-17), length (bits18-19)
            ctx.Dr7 = (ctx.Dr7 & ~0xF0003) | 0x1 | (condition << 16) | (length << 18)
        else:
            ctx.Dr7 = ctx.Dr7 & ~0x1
            ctx.Dr0 = 0

        ctx.ContextFlags = CONTEXT_DEBUG_REGISTERS
        return bool(kernel32.SetThreadContext(h, ctypes.byref(ctx)))
    finally:
        kernel32.CloseHandle(h)


def watch_address(pid: int, address: int, timeout_seconds: float = 30.0, max_hits: int = 5,
                   after_arm=None, condition=COND_WRITE, length=LEN_4, capture_registers=False):
    """
    Attach to pid as a debugger, set a HW breakpoint on `address` on every
    thread, and collect hits (RIP, and optionally full register context) of
    whichever thread(s) trigger it until timeout_seconds elapses or
    max_hits is reached. Always detaches (and never kills the target)
    before returning.

    after_arm: optional callback(armed_thread_ids) invoked right after
    breakpoints are set, before the wait loop starts.
    """
    if not kernel32.DebugActiveProcess(pid):
        raise ctypes.WinError(ctypes.get_last_error())

    # critical: if *our* process dies/crashes while attached, do NOT take
    # the debuggee down with us
    kernel32.DebugSetProcessKillOnExit(False)

    hits = []
    try:
        tids = _list_thread_ids(pid)
        armed = []
        for tid in tids:
            if _set_hw_breakpoint_on_thread(tid, address, True, condition=condition, length=length):
                armed.append(tid)

        if after_arm is not None:
            after_arm(armed)

        deadline = time.time() + timeout_seconds
        ev = DEBUG_EVENT()

        while time.time() < deadline and len(hits) < max_hits:
            remaining_ms = max(1, int((deadline - time.time()) * 1000))
            if not kernel32.WaitForDebugEvent(ctypes.byref(ev), min(remaining_ms, 1000)):
                continue

            continue_status = DBG_CONTINUE

            if ev.dwDebugEventCode == EXCEPTION_DEBUG_EVENT:
                code = ev.u.Exception.ExceptionRecord.ExceptionCode
                if code == EXCEPTION_SINGLE_STEP:
                    h = kernel32.OpenThread(THREAD_ALL_ACCESS, False, ev.dwThreadId)
                    if h:
                        ctx = CONTEXT()
                        ctx.ContextFlags = CONTEXT_CONTROL | (CONTEXT_INTEGER if capture_registers else 0)
                        if kernel32.GetThreadContext(h, ctypes.byref(ctx)):
                            if capture_registers:
                                hits.append((ev.dwThreadId, ctx.Rip, {
                                    "rax": ctx.Rax, "rbx": ctx.Rbx, "rcx": ctx.Rcx, "rdx": ctx.Rdx,
                                    "rsi": ctx.Rsi, "rdi": ctx.Rdi, "rbp": ctx.Rbp, "rsp": ctx.Rsp,
                                    "r8": ctx.R8, "r9": ctx.R9, "r10": ctx.R10, "r11": ctx.R11,
                                    "r12": ctx.R12, "r13": ctx.R13, "r14": ctx.R14, "r15": ctx.R15,
                                }))
                            else:
                                hits.append((ev.dwThreadId, ctx.Rip))
                        kernel32.CloseHandle(h)
                else:
                    continue_status = DBG_EXCEPTION_NOT_HANDLED

            if not kernel32.ContinueDebugEvent(ev.dwProcessId, ev.dwThreadId, continue_status):
                break

        # a new thread could have spawned after we enumerated; that's fine,
        # this is a best-effort observation tool, not a permanent hook
        for tid in armed:
            _set_hw_breakpoint_on_thread(tid, address, False)

    finally:
        kernel32.DebugActiveProcessStop(pid)

    return hits


def watch_write(pid: int, address: int, timeout_seconds: float = 30.0, max_hits: int = 5, after_arm=None):
    """Backward-compatible wrapper: 4-byte write watchpoint, RIP-only hits."""
    return watch_address(pid, address, timeout_seconds, max_hits, after_arm, condition=COND_WRITE, length=LEN_4)


def _set_hw_breakpoints_on_thread(tid: int, specs: list, enable: bool):
    """
    specs: list of up to 4 (address, condition, length) tuples, mapped to
    Dr0-Dr3 in order. Only touches the debug-register slots actually used
    (0..len(specs)-1) - other slots on the thread are left alone.
    """
    h = kernel32.OpenThread(THREAD_ALL_ACCESS, False, tid)
    if not h:
        return False

    try:
        ctx = CONTEXT()
        ctx.ContextFlags = CONTEXT_DEBUG_REGISTERS
        if not kernel32.GetThreadContext(h, ctypes.byref(ctx)):
            return False

        dr_names = ["Dr0", "Dr1", "Dr2", "Dr3"]
        for i, (address, condition, length) in enumerate(specs[:4]):
            if enable:
                setattr(ctx, dr_names[i], address)
                # Li (enable local) = bit(2*i), condition = bits(16+4*i .. 17+4*i),
                # length = bits(18+4*i .. 19+4*i)
                mask = 0x3 << (2 * i) | 0xF << (16 + 4 * i)
                ctx.Dr7 = (ctx.Dr7 & ~mask) | (0x1 << (2 * i)) | (condition << (16 + 4 * i)) | (length << (18 + 4 * i))
            else:
                setattr(ctx, dr_names[i], 0)
                ctx.Dr7 = ctx.Dr7 & ~(0x3 << (2 * i))

        ctx.ContextFlags = CONTEXT_DEBUG_REGISTERS
        return bool(kernel32.SetThreadContext(h, ctypes.byref(ctx)))
    finally:
        kernel32.CloseHandle(h)


def watch_addresses(pid: int, specs: list, timeout_seconds: float = 30.0, max_hits: int = 20,
                     after_arm=None, capture_registers=True, capture_stack_bytes=0):
    """
    Like watch_address, but arms up to 4 independent (address, condition,
    length) specs simultaneously (Dr0-Dr3) on every thread, and tags each
    hit with which slot index (0-3) fired, decoded from Dr6.

    capture_stack_bytes: if > 0, reads this many bytes starting at RSP
    SYNCHRONOUSLY at the moment of each hit (before ContinueDebugEvent
    resumes the thread) via a separate PROCESS_VM_READ handle - stack
    memory is transient and gets overwritten as soon as execution
    resumes, so this can NOT be done afterward from the caller's side.

    specs: list of up to 4 (address, condition, length) tuples.
    Returns: list of (thread_id, rip, slot_index, registers_or_None, stack_bytes_or_None).
    """
    if not kernel32.DebugActiveProcess(pid):
        raise ctypes.WinError(ctypes.get_last_error())

    kernel32.DebugSetProcessKillOnExit(False)

    read_handle = None
    if capture_stack_bytes > 0:
        read_handle = kernel32.OpenProcess(PROCESS_VM_READ | PROCESS_QUERY_INFORMATION, False, pid)

    hits = []
    try:
        tids = _list_thread_ids(pid)
        armed = []
        for tid in tids:
            if _set_hw_breakpoints_on_thread(tid, specs, True):
                armed.append(tid)

        if after_arm is not None:
            after_arm(armed)

        deadline = time.time() + timeout_seconds
        ev = DEBUG_EVENT()

        while time.time() < deadline and len(hits) < max_hits:
            remaining_ms = max(1, int((deadline - time.time()) * 1000))
            if not kernel32.WaitForDebugEvent(ctypes.byref(ev), min(remaining_ms, 1000)):
                continue

            continue_status = DBG_CONTINUE

            if ev.dwDebugEventCode == EXCEPTION_DEBUG_EVENT:
                code = ev.u.Exception.ExceptionRecord.ExceptionCode
                if code == EXCEPTION_SINGLE_STEP:
                    h = kernel32.OpenThread(THREAD_ALL_ACCESS, False, ev.dwThreadId)
                    if h:
                        ctx = CONTEXT()
                        ctx.ContextFlags = CONTEXT_CONTROL | CONTEXT_DEBUG_REGISTERS | (
                            CONTEXT_INTEGER if capture_registers else 0)
                        if kernel32.GetThreadContext(h, ctypes.byref(ctx)):
                            slot_index = -1
                            for i in range(4):
                                if ctx.Dr6 & (1 << i):
                                    slot_index = i
                                    break
                            regs = None
                            if capture_registers:
                                regs = {
                                    "rax": ctx.Rax, "rbx": ctx.Rbx, "rcx": ctx.Rcx, "rdx": ctx.Rdx,
                                    "rsi": ctx.Rsi, "rdi": ctx.Rdi, "rbp": ctx.Rbp, "rsp": ctx.Rsp,
                                    "r8": ctx.R8, "r9": ctx.R9, "r10": ctx.R10, "r11": ctx.R11,
                                    "r12": ctx.R12, "r13": ctx.R13, "r14": ctx.R14, "r15": ctx.R15,
                                }
                            stack_bytes = None
                            if read_handle and capture_stack_bytes > 0:
                                buf = ctypes.create_string_buffer(capture_stack_bytes)
                                bytes_read = ctypes.c_size_t(0)
                                if kernel32.ReadProcessMemory(read_handle, ctypes.c_void_p(ctx.Rsp), buf,
                                                               capture_stack_bytes, ctypes.byref(bytes_read)):
                                    stack_bytes = buf.raw[:bytes_read.value]
                            hits.append((ev.dwThreadId, ctx.Rip, slot_index, regs, stack_bytes))
                            # clear Dr6 status bits so the next real hit is unambiguous
                            ctx.Dr6 = 0
                            # CRITICAL for EXECUTE breakpoints (bug found 2026-08-23): without
                            # setting the Resume Flag (EFLAGS bit 16), the CPU re-triggers the
                            # SAME instruction breakpoint the instant execution resumes (RIP is
                            # still sitting AT the breakpoint address) - the thread never
                            # actually advances, producing a flood of identical hits instead of
                            # real progress. WRITE breakpoints don't need this (they trap AFTER
                            # the write, RIP is already past it) but it's harmless to set always.
                            ctx.EFlags |= (1 << 16)
                            ctx.ContextFlags = CONTEXT_DEBUG_REGISTERS | CONTEXT_CONTROL
                            kernel32.SetThreadContext(h, ctypes.byref(ctx))
                        kernel32.CloseHandle(h)
                else:
                    continue_status = DBG_EXCEPTION_NOT_HANDLED

            if not kernel32.ContinueDebugEvent(ev.dwProcessId, ev.dwThreadId, continue_status):
                break

        for tid in armed:
            _set_hw_breakpoints_on_thread(tid, specs, False)

    finally:
        kernel32.DebugActiveProcessStop(pid)
        if read_handle:
            kernel32.CloseHandle(read_handle)

    return hits


if __name__ == "__main__":
    import struct
    import subprocess
    import threading

    import pymem

    # NOTE: WriteProcessMemory from *our* process would NOT trigger a
    # hardware breakpoint (the target CPU never executes an instruction for
    # it - the kernel just copies bytes in). To genuinely validate the
    # mechanism we need the *target's own thread* to execute a write
    # instruction, so we inject a tiny (17-byte) remote-thread shellcode
    # that does exactly that: `mov rax, <addr>; mov dword [rax], <value>; ret`.
    # This is the same class of operation as CreateRemoteThread-based
    # injectors, run only against a disposable local notepad.exe we launch
    # and kill ourselves - never against the game.

    def _setup_notepad_target():
        proc = subprocess.Popen(["notepad.exe"])
        time.sleep(3)
        pm = pymem.Pymem()
        pm.open_process_from_id(proc.pid)
        print(f"process_handle={pm.process_handle}")
        watch_addr = pm.allocate(64)
        shellcode_addr = pm.allocate(64)
        print(f"watch_addr=0x{watch_addr:X} shellcode_addr=0x{shellcode_addr:X} pid={proc.pid}")

        shellcode = (
            b"\x48\xB8" + struct.pack("<Q", watch_addr) +  # mov rax, watch_addr
            b"\xC7\x00" + struct.pack("<i", 1234) +        # mov dword [rax], 1234
            b"\xC3"                                        # ret
        )
        pm.write_bytes(shellcode_addr, shellcode, len(shellcode))
        return proc, pm, watch_addr, shellcode_addr

    def _make_trigger(pm, shellcode_addr):
        # "thread hijack": suspend an *existing* thread, redirect its Rip to
        # our shellcode with a manually pushed return address, resume it -
        # the shellcode's `ret` lands it back exactly where it was. This
        # avoids relying on APC alertable-wait timing (which GetMessage-style
        # loops don't reliably guarantee) for a deterministic self-test.
        def trigger_write_on_existing_thread(armed_tids):
            def _later():
                time.sleep(1.5)
                if not armed_tids:
                    print("no armed threads to target!")
                    return
                # try each armed tid in turn - a thread can legitimately exit
                # between enumeration and OpenThread, that's a harness-timing
                # quirk, not a real failure of the mechanism
                h = None
                tid = None
                for candidate_tid in armed_tids:
                    h = kernel32.OpenThread(THREAD_ALL_ACCESS, False, candidate_tid)
                    if h:
                        tid = candidate_tid
                        break
                    print(f"OpenThread failed for tid {candidate_tid}: {ctypes.get_last_error()} - trying next")
                if not h:
                    print("no openable thread found among armed_tids!")
                    return
                print(f"Hijacking already-armed existing thread {tid} to run the write...")
                try:
                    kernel32.SuspendThread(h)
                    ctx = CONTEXT()
                    ctx.ContextFlags = CONTEXT_CONTROL | CONTEXT_INTEGER
                    if not kernel32.GetThreadContext(h, ctypes.byref(ctx)):
                        print(f"GetThreadContext failed: {ctypes.get_last_error()}")
                        kernel32.ResumeThread(h)
                        return

                    original_rip = ctx.Rip
                    new_rsp = (ctx.Rsp - 0x200) & ~0xF
                    new_rsp -= 8
                    pm.write_bytes(new_rsp, struct.pack("<Q", original_rip), 8)

                    ctx.Rsp = new_rsp
                    ctx.Rip = shellcode_addr
                    ctx.ContextFlags = CONTEXT_CONTROL | CONTEXT_INTEGER
                    if not kernel32.SetThreadContext(h, ctypes.byref(ctx)):
                        print(f"SetThreadContext failed: {ctypes.get_last_error()}")

                    kernel32.ResumeThread(h)
                finally:
                    kernel32.CloseHandle(h)

            threading.Thread(target=_later, daemon=True).start()

        return trigger_write_on_existing_thread

    print("Self-test 1: launching notepad.exe (WRITE breakpoint)...")
    proc1, pm1, watch_addr1, shellcode_addr1 = _setup_notepad_target()
    trigger1 = _make_trigger(pm1, shellcode_addr1)

    print("Watching for the write via hardware breakpoint (hijacked existing thread)...")
    hits = watch_write(proc1.pid, watch_addr1, timeout_seconds=8, max_hits=1, after_arm=trigger1)
    print(f"Hits: {[(tid, hex(rip)) for tid, rip in hits]}")

    written_back = pm1.read_int(watch_addr1)
    print(f"Value actually written: {written_back} (expected 1234)")

    if hits and written_back == 1234:
        print("SELF-TEST 1 PASSED: watchpoint correctly caught the target's own write, RIP captured.")
    else:
        print("SELF-TEST 1 FAILED: mechanism did not work as expected - do NOT point this at the game yet.")

    proc1.terminate()

    # ONE-OFF (2026-08-23): second self-test specifically for EXECUTE
    # breakpoints, added after finding live (against the real game) that
    # without setting the Resume Flag (EFLAGS bit 16) on continue, the CPU
    # re-triggers the SAME instruction breakpoint forever instead of
    # advancing - the target thread never makes real progress. Uses its
    # OWN fresh notepad.exe instance, separate from self-test 1 - reusing
    # the same process back-to-back left every thread unopenable
    # (ERROR_INVALID_PARAMETER), strongly suggesting the thread-hijack in
    # test 1 leaves that specific notepad instance in a bad state
    # afterward. Confirm we get exactly ONE hit AND the write still
    # completes (proving execution genuinely advanced past the trapped
    # instruction instead of getting stuck).
    print("\nSelf-test 2: launching a FRESH notepad.exe (EXECUTE breakpoint, resume-flag fix)...")
    proc2, pm2, watch_addr2, shellcode_addr2 = _setup_notepad_target()
    trigger2 = _make_trigger(pm2, shellcode_addr2)

    hits2 = watch_addresses(proc2.pid, [(shellcode_addr2, COND_EXECUTE, LEN_1)], timeout_seconds=8, max_hits=5,
                             after_arm=trigger2, capture_registers=False)
    print(f"Hits: {[(tid, hex(rip)) for tid, rip, _, _, _ in hits2]}")

    try:
        written_back2 = pm2.read_int(watch_addr2)
    except Exception as e:
        written_back2 = None
        print(f"read_int failed: {type(e).__name__}: {e}")
    print(f"Value actually written: {written_back2} (expected 1234)")

    if len(hits2) == 1 and written_back2 == 1234:
        print("SELF-TEST 2 PASSED: single hit, execution genuinely advanced past the breakpoint.")
    elif len(hits2) > 1:
        print(f"SELF-TEST 2 FAILED: got {len(hits2)} hits for one call - still re-triggering, do NOT use "
              f"EXECUTE breakpoints against the game yet.")
    else:
        print("SELF-TEST 2 FAILED: unexpected result - do NOT use EXECUTE breakpoints against the game yet.")

    proc2.terminate()
