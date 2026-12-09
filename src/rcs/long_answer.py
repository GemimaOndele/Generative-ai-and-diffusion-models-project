"""Bounded generation continuation without silently deleting answer text."""
MAX_QUESTION=3000
MAX_HISTORY_REPLY=12000
MAX_PARTS=4

def complete_answer(messages, generate_part, max_parts=MAX_PARTS, on_progress=None):
    parts=[]
    current=messages
    for _ in range(max_parts):
        try:
            text,reason=generate_part(current)
        except (OSError,ValueError,RuntimeError,TypeError,KeyError,IndexError):
            if not parts:
                raise
            return "\n".join(parts),False,"engine_error"
        if not isinstance(text,str) or not text.strip():
            if not parts:
                raise ValueError("empty response")
            return "\n".join(parts),False,"empty_continuation"
        # Stop obvious repetition, but never silently remove a unique passage.
        if any(text.strip()==p.strip() for p in parts):
            return "\n".join(parts),False,"repeated_continuation"
        parts.append(text.strip())
        if on_progress is not None:
            on_progress("\n".join(parts))
        if reason=="stop":
            return "\n".join(parts),True,"stop"
        if reason!="length":
            return "\n".join(parts),False,"engine_stop"
        # Reuse the trusted system instructions, the original question and the
        # end of the last passage. Do not copy the growing answer into context.
        current=[messages[0],messages[-1],{"role":"assistant","content":parts[-1][-900:]},
                 {"role":"user","content":"Continue exactly where you stopped, in the requested language. Finish any interrupted list item and then the remaining items. Do not repeat earlier passages. Use complete words and sentences. Finish the requested answer."}]
    return "\n".join(parts),False,"resource_budget"
