/* SPDX-License-Identifier: GPL-3.0-only
 * Teachie Beachie: original course opcode assignments from tools/mkcourse.py. TATER additions follow. */
#ifndef TATER_COURSE4_WORDS_H
#define TATER_COURSE4_WORDS_H
enum { CK_SETUP = 0, CK_CARD = 1, CK_BIG = 2, CK_STRIP = 3, CK_STRIP_TOP = 4, CK_STRIP_CORNER = 5, CK_REPLY = 6, CK_WAIT = 7, CK_PLAY = 8, CK_ECHO = 9 };
enum { CT_TEXT = 1, CT_LEFT = 2, CT_RIGHT = 3, CT_DO = 4, CT_UNTIL = 5, CT_HINT = 6, CT_PLAY = 7, CT_ECHO = 8, CT_WAIT = 9, CT_SILENT = 10, CT_PAGE = 11, CT_FOLLOW = 12, CT_SETUP = 13, CT_RIGHTTXT = 14, CT_WRONGTXT = 15, CT_LIGHTS = 16 };
enum { CE_GOTO = 1, CE_RIGHT = 2, CE_WRONG = 3, CE_SETUP = 4 };
enum { CD_PRESS = 1, CD_HOLD = 2, CD_TAP = 3, CD_LONG = 4, CD_KHOLD = 5, CD_TURN = 6, CD_ANY = 7, CD_LETGO = 8 };
enum { CS_NEW = 1, CS_SONG = 2, CS_PATTERN = 3, CS_EMPTY = 4, CS_STEPS = 5, CS_ADD = 6, CS_TRACK = 7, CS_TEMPO = 8, CS_SWING = 9, CS_PAGE = 10, CS_PLAY = 11, CS_STOP = 12, CS_MUTE = 13, CS_SOLO = 14, CS_UNMUTE = 15, CS_SOUND = 16, CS_LEVEL = 17, CS_PICK = 18, CS_KEY = 19, CS_FILLEMPTY = 20, CS_LINES = 21, CS_SONGMODE = 22, CS_MFILT = 23, CS_SEND = 24, CS_RECOFF = 25 };
enum { CC_PLAYING = 1, CC_STOPPED = 2, CC_RECORDING = 3, CC_NOTREC = 4, CC_ARMED = 5, CC_SONGPLAY = 6, CC_SONGREC = 7, CC_FILLON = 8, CC_PUNCHON = 9, CC_NOMUTE = 10, CC_NOSOLO = 11, CC_TRACKIS = 12, CC_PAGEIS = 13, CC_MUTED = 14, CC_SOLOED = 15, CC_HAS = 16, CC_HASNO = 17, CC_EMPTY = 18, CC_NUM = 19, CC_SOUNDCHG = 20, CC_SOUNDIS = 21, CC_INSERT = 22, CC_ONPAT = 23, CC_PATHAS = 24, CC_SAYS = 25, CC_SAYSONLY = 26, CC_PRESSED = 27, CC_TWICE = 28, CC_TURNED = 29, CC_LINEPAT = 30, CC_LINEBARS = 31, CC_PICKED = 32 };
enum { CN_TEMPO = 0, CN_SWING = 1, CN_MFILT = 2, CN_DUST = 3, CN_DUCK = 4, CN_TRK = 5, CN_VALUE = 6, CN_NOTES = 7, CN_LONGEST = 8, CN_SOFTEST = 9, CN_LOUDEST = 10, CN_FILLS = 11, CN_HARD = 12, CN_SOFT = 13, CN_PATTERNS = 14, CN_TRACKS = 15, CN_LINES = 16, CN_PLAYED = 17 };
enum { CP_LEVEL = 0, CP_PAN = 1, CP_CHORUS = 2, CP_DELAY = 3, CP_REVERB = 4, CP_FILTER = 5, CP_STEPS = 6, CP_SWING = 7, CP_QUANT = 8, CP_GATE = 9 };
enum { CW_SECOND = 0, CW_BAR = 1, CW_BEAT = 2, CW_UNTIL = 3 };
enum { CM_ABOVE = 0, CM_BELOW = 1, CM_IS = 2, CM_IS_NOT = 3, CM_AT_LEAST = 4, CM_AT_MOST = 5, CM_CHANGED = 6 };
/* Host moves carry three bytes just like the panel moves. A pause is in
 * centiseconds, low then high. ANSWER uses 0 = left, 1 = right. */
enum { CT_ROBOT = 17, CD_PAUSE = 9, CD_IDLE = 10, CD_ANSWER = 11 };
enum { CF_BEGINNERS_ONLY = 1, CF_CONNECTED_ONLY = 2, CF_CONFIRM_LOADS = 4 };
enum { CP_SCALE = 10, CP_CHORD = 11, CP_ARP_MODE = 12, CP_ARP_RATE = 13, CP_ARP_OCTAVE = 14 };
enum { CC_DIAL = 33, CC_LAYER = 34, CC_LIVE_SECTION = 35, CC_CHAIN = 36,
       CC_ENTRY = 37, CC_SONGMODE = 38, CC_DRUMLEVEL = 39 };
enum { CN_RECORDED = 18, CS_SONGLEN = 26, CS_ENTRY = 27, CS_FRESH_SONG = 28 };
enum { CT_DIAL = 18, CW_SONG_END = 4, CC_FAVORITE = 40, CC_SECTION_SAVED = 41, CC_PUNCH_FX = 42, CC_ECHO_THROW = 43 };
#define TC4_SET_ARGS "","","c","sc","t","tn","tqvbM","t","H","v","P","","","m","m","","tS","tv","d","pj","","L","j","u","tjv","","i","l",""
#define TC4_CON_ARGS "","","","","","","","","","","","","t","P","tb","tb","tqM","tqM","t","N","t","tbS","tab","ts","tsb","S","S","k","k","e","ls","ln","d","En","kb","s","C","l","b","dsM","j","","F",""
#endif
