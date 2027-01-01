"""Read only CPU thermal zones. Their IDs are not logical CPU numbers."""
import ctypes as ct
import struct
import sys
from pathlib import Path

def decode(kind, data):
    if kind == b'flt ' and len(data)==4:
        value=struct.unpack('<f',data)[0]
    elif kind == b'sp78' and len(data)==2:
        value=int.from_bytes(data,'big',signed=True)/256
    else:
        return None
    return round(value) if 0<value<=130 else None

def apple_reader():
    io=ct.CDLL('/System/Library/Frameworks/IOKit.framework/IOKit')
    port,ptr,sz=ct.c_uint32,ct.c_void_p,ct.c_size_t
    io.IOServiceMatching.argtypes=[ct.c_char_p]
    io.IOServiceMatching.restype=ptr
    io.IOServiceGetMatchingService.argtypes=[port,ptr]
    io.IOServiceGetMatchingService.restype=port
    io.IOServiceOpen.argtypes=[port,port,port,ct.POINTER(port)]
    io.IOObjectRelease.argtypes=[port]
    call=io.IOConnectCallStructMethod
    call.argtypes=[port,port,ptr,sz,ptr,ct.POINTER(sz)]
    task=port.in_dll(ct.CDLL(None),'mach_task_self_')
    service=io.IOServiceGetMatchingService(0,io.IOServiceMatching(b'AppleSMC'))
    if not service:
        raise OSError('No AppleSMC')
    conn=port()
    try:
        if io.IOServiceOpen(service,task,0,ct.byref(conn)):
            raise OSError('SMC unavailable')
    finally:
        io.IOObjectRelease(service)

    def request(key,length):
        # AppleSMC user client: key at 0, keyInfo at 28, command at 42.
        req,reply=ct.create_string_buffer(80),ct.create_string_buffer(80)
        struct.pack_into('<I',req,0,int.from_bytes(key.encode(),'big'))
        struct.pack_into('<I',req,28,length)
        req[42]=5 if length else 9  # read bytes or read key metadata
        size=sz(80)
        if not call(conn,2,req,80,reply,ct.byref(size)) and size.value==80 and reply.raw[40]==0:
            return reply.raw
        return None

    keys=("Te05 Te0S Te09 Te0H Te06 Te0T Te07 Te08 Te0c Te0h Te0i Te0L Te0P "
          "Tp01 Tp05 Tp09 Tp0D Tp0V Tp0Y Tp0b Tp0e Tp0H Tp0a Tp0d Tp0E Tp0f "
          "Tp0G Tp0I Tp0j Tp0L Tp0m Tp0O Tp0p Tp0P Tp0R Tp0T Tp0u Tp0U "
          "Tp0X Tp0y Tp1h Tp1l Tp1p Tp1t").split()
    sensors={}
    for key in keys:
        info=request(key,0)
        if info:
            length,kind=struct.unpack_from('<II',info,28)
            kind=kind.to_bytes(4,'big')
            if (kind,length) in ((b'flt ',4),(b'sp78',2)):
                sensors[key]=(kind,length)
    def read():
        values=[]
        for key,(kind,n) in sensors.items():
            data=request(key,n)
            if data:
                c=decode(kind,data[48:48+n])
                if c is not None:
                    values.append(dict(label=key,c=c))
        return values
    return read

def reader(mac):
    if mac:
        if sys.platform=='darwin':
            try:
                return apple_reader()
            except (OSError,AttributeError,ValueError):
                pass
        return lambda: []
    files=[]
    for chip in Path('/sys/class/hwmon').glob('hwmon*'):
        try:
            if (chip/'name').read_text().strip() not in ('coretemp','k10temp','zenpower'):
                continue
            for label in sorted(chip.glob('temp*_label')):
                name=label.read_text().strip().replace('Package id ','Pkg ')
                files.append((name[:9],label.with_name(label.name.replace('_label','_input'))))
        except OSError:
            continue
    def read():
        values=[]
        for name,path in files:
            try:
                c=round(int(path.read_text())/1000)
                if 0<c<=130:
                    values.append(dict(label=name,c=c))
            except (ValueError,OSError):
                continue
        return values
    return read
