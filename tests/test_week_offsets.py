"""Days and weeks out: "a week from today", "in two weeks", "in 3 days at 5 pm".

`python3 tests/test_week_offsets.py`. Stubs the Home Assistant modules intents.py imports.

Days and weeks name a DAY, so they land at the time that was said, or at the default time
when none was - the same as "on Friday". Seconds, minutes and hours stay a stopwatch.
"""
import sys, types, datetime, importlib.util

for name in ["homeassistant","homeassistant.core","homeassistant.exceptions",
             "homeassistant.helpers","homeassistant.helpers.storage","homeassistant.util",
             "homeassistant.util.dt","homeassistant.helpers.entity_registry",
             "homeassistant.helpers.intent","dateutil","dateutil.rrule"]:
    sys.modules.setdefault(name, types.ModuleType(name))
sys.modules["homeassistant.core"].HomeAssistant=object
sys.modules["homeassistant.exceptions"].HomeAssistantError=Exception
sys.modules["homeassistant.helpers.storage"].Store=object
sys.modules["homeassistant.helpers"].entity_registry=sys.modules["homeassistant.helpers.entity_registry"]
sys.modules["homeassistant.helpers"].intent=sys.modules["homeassistant.helpers.intent"]
class _IH: pass
sys.modules["homeassistant.helpers.intent"].IntentHandler=_IH
sys.modules["homeassistant.helpers.intent"].Intent=object
sys.modules["homeassistant.helpers.intent"].IntentResponse=object
sys.modules["homeassistant.helpers.intent"].async_register=lambda *a: None
LOCAL=datetime.timezone(datetime.timedelta(hours=-6))
dt=sys.modules["homeassistant.util.dt"]
dt.DEFAULT_TIME_ZONE=LOCAL
dt.parse_time=lambda v: datetime.time(*map(int, v.split(":"))) if isinstance(v,str) else v
dt.parse_datetime=lambda v: None
dt.now=lambda: datetime.datetime(2026,12,5,9,48,tzinfo=LOCAL)
dt.as_local=lambda d: d
import dateutil.rrule as _rr
_rr.rrulestr=lambda *a, **k: None

import os, pathlib
SRC = pathlib.Path(os.environ.get("FGR_SRC") or
                   pathlib.Path(__file__).resolve().parent.parent
                   / "custom_components" / "fiendishly_reminders")
pkg=types.ModuleType("fr"); pkg.__path__=[str(SRC)]
sys.modules["fr"]=pkg
for m in ("const","store","intents"):
    sp=importlib.util.spec_from_file_location("fr."+m, SRC / f"{m}.py")
    mod=importlib.util.module_from_spec(sp); sys.modules["fr."+m]=mod; sp.loader.exec_module(mod)
it=sys.modules["fr.intents"]

NOW=datetime.datetime(2026,12,5,9,48,tzinfo=LOCAL)    # a Saturday, 9:48am
BARE=(8,15)
ok=True

def slots(**kw):
    return {k: {"value": v} for k, v in kw.items()}

def check(label, got, want):
    global ok
    if got != want:
        ok=False; print(f"FAIL {label}\n      got {got}, wanted {want}")
    else:
        print(f"ok   {label}")

def on(month, day, hour, minute):
    return datetime.datetime(2026, month, day, hour, minute, tzinfo=LOCAL)

def fallback(sentence):
    """What "remind me <sentence>" schedules: (task, due) or None."""
    got = it._task_and_time(sentence, NOW, BARE)
    return None if got is None else (got[0], got[1])

# ---------------------------------------------------------------- "X from today"
check("a week from today",
      fallback("to call the dentist a week from today"), ("call the dentist", on(12,12,8,15)))
check("a week from today at 3 pm",
      fallback("to call the dentist a week from today at 3 pm"), ("call the dentist", on(12,12,15,0)))
check("a week from today at three p.m. (spoken)",
      fallback("to call the dentist a week from today at three p.m."), ("call the dentist", on(12,12,15,0)))
check("a week from tomorrow",
      fallback("to call the dentist a week from tomorrow"), ("call the dentist", on(12,13,8,15)))
check("two weeks from now",
      fallback("to call the dentist two weeks from now"), ("call the dentist", on(12,19,8,15)))
check("3 days from today in the evening",
      fallback("to call the dentist 3 days from today in the evening"), ("call the dentist", on(12,8,19,0)))
check("a week from tonight",
      fallback("to call the dentist a week from tonight"), ("call the dentist", on(12,12,21,0)))
check("time first: a week from today at 3 pm to ...",
      fallback("a week from today at 3 pm to call the dentist"), ("call the dentist", on(12,12,15,0)))

# ---------------------------------------------------------------- "in N weeks / days"
check("in a week",
      fallback("to call the dentist in a week"), ("call the dentist", on(12,12,8,15)))
check("in two weeks at 10 am",
      fallback("to call the dentist in two weeks at 10 am"), ("call the dentist", on(12,19,10,0)))
check("in 7 days",
      fallback("to call the dentist in 7 days"), ("call the dentist", on(12,12,8,15)))
check("in 3 days at 5 pm keeps the 5 pm",
      fallback("to call the dentist in 3 days at 5 pm"), ("call the dentist", on(12,8,17,0)))

# ---------------------------------------------------------------- unchanged
check("in 20 minutes is still a stopwatch",
      fallback("to call the dentist in 20 minutes"), ("call the dentist", NOW + datetime.timedelta(minutes=20)))
check("in 2 hours is still a stopwatch",
      fallback("to call the dentist in 2 hours"), ("call the dentist", NOW + datetime.timedelta(hours=2)))
check("tomorrow at 3 pm",
      fallback("to call the dentist tomorrow at 3 pm"), ("call the dentist", on(12,6,15,0)))
check("on Friday at 3 pm",
      fallback("to call the dentist on Friday at 3 pm"), ("call the dentist", on(12,11,15,0)))
check("no task, no reminder", fallback("in a week"), None)
_, due, rule = it._read_time("to stretch every day for the next 2 weeks", NOW, BARE)
check("a weekly bound is still a bound, not a start date", rule is not None, True)

# ---------------------------------------------------------------- the "when?" answer
check("answer: a week from today", it._read_time("a week from today", NOW, BARE)[1], on(12,12,8,15))
check("answer: in two weeks at 6 pm", it._read_time("in two weeks at 6 pm", NOW, BARE)[1], on(12,19,18,0))

# ---------------------------------------------------------------- voice grammar slots
check("slots: 2 weeks at 9 am",
      it.when_from_slots(NOW, slots(rel_num=2, rel_unit="weeks", hour=9, ampm="am"), BARE), on(12,19,9,0))
check("slots: 3 days, no time",
      it.when_from_slots(NOW, slots(rel_num=3, rel_unit="days"), BARE), on(12,8,8,15))
check("slots: 20 minutes",
      it.when_from_slots(NOW, slots(rel_num=20, rel_unit="minutes"), BARE), NOW + datetime.timedelta(minutes=20))

# ---------------------------------------------------------------- the read-back
check("read-back a week out names the date", it.day_phrase(on(12,12,8,15), NOW), " on Saturday, December 12")
check("read-back within the week names the day", it.day_phrase(on(12,8,8,15), NOW), " on Tuesday")
check("read-back tomorrow", it.day_phrase(on(12,6,8,15), NOW), " tomorrow")

print("\nPASS" if ok else "\nFAILED"); sys.exit(0 if ok else 1)
