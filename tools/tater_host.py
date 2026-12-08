# SPDX-License-Identifier: GPL-3.0-only
"""Computer-led TATER card and gesture interpreter. A transport supplies request/reply."""
class Matcher:
    def __init__(self, record):
        self.moves = [tuple(record[i:i+3]) for i in range(3,3+3*record[2],3)]
        self.down = False
        self.turns = 0

    def feed(self, control, delta):
        op, target, goal = self.moves[0]
        if op == 2:
            if control == target:
                self.down = delta > 0
                self.turns = 0
                return False
            if not self.down:
                return False
            op, target, goal = self.moves[1]
        if control != target:
            return False
        if op == 6:
            goal = goal if goal < 128 else goal-256
            self.turns = max(0,self.turns + (delta if goal>0 else -delta))
            return self.turns >= abs(goal)
        if delta > 0:
            self.down = True
            return False
        return self.down


MASK = (1<<21)-1


def u21(n):
    return bytes((n&127,(n>>7)&127,(n>>14)&127))


def from_u21(data):
    return data[0] | data[1]<<7 | data[2]<<14


def pack7(data):
    out=bytearray()
    for i in range(0,len(data),7):
        group=data[i:i+7]
        out.append(sum((v>>7)<<j for j,v in enumerate(group)))
        out.extend(v&127 for v in group)
    return bytes(out)


def present(revision, number, step, record=b""):
    return bytes([6])+u21(revision)+bytes([number,step])+pack7(record)


def claim(fit):
    return bytes([8,1])+fit.encode("ascii")+bytes([0])


def state(reply):
    op,rc,mode,lesson,step,view=reply[:6]
    if (op,rc)!=(1,0) or len(reply)!=12:
        raise ValueError("invalid TATER state")
    return mode,lesson,step,view,from_u21(reply[6:9]),from_u21(reply[9:12])


def events(reply):
    if reply[0]!=7 or len(reply)<5:
        raise ValueError("invalid TATER event response")
    cursor=from_u21(reply[2:5])
    if reply[1]==6:
        return cursor,None
    if reply[1] or (len(reply)-5)%5:
        raise ValueError("invalid TATER event list")
    return cursor,[(from_u21(reply[i:i+3]),reply[i+3],reply[i+4]-64) for i in range(5,len(reply),5)]


class ComputerLesson:
    """Keep progression on the computer; the instrument presents a single step."""
    def __init__(self, exchange, fit, number, records):
        self.exchange, self.number, self.records = exchange, number, records
        if bytes(exchange(bytes([0]))) != bytes([0,0,1])+fit.encode('ascii')+bytes([0]):
            raise ValueError("the connected firmware has a different fit")
        self.send(claim(fit))
        self.step=0
        self.show_next()

    def send(self, data):
        reply=self.exchange(data)
        if tuple(reply[:2])!=(data[0],0):
            raise RuntimeError(f"TATER command {data[0]} returned {list(reply)}")
        return reply

    def show_next(self):
        self.step+=1
        _,_,_,_,rev,cursor=state(self.send(bytes([1])))
        active=self.step<=len(self.records)
        self.send(present(rev,self.number,self.step if active else 0,self.records[self.step-1] if active else b""))
        _,_,_,_,self.revision,_=state(self.send(bytes([1])))
        # A learner can touch the new prompt before the state reply returns.
        # Start at the pre-presentation cursor and filter on the new revision.
        self.cursor=cursor
        self.matcher=Matcher(self.records[self.step-1]) if active else None

    def poll(self):
        if not self.matcher: return True
        self.cursor,entries=events(self.exchange(bytes([7])+u21(self.cursor)))
        if entries is None:
            self.matcher=Matcher(self.records[self.step-1])
            return False
        for rev,control,change in entries:
            if rev==self.revision and self.matcher.feed(control,change):
                self.show_next()
                break
        return self.matcher is None
