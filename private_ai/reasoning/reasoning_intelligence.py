"""Bounded forward chaining over explicit signed propositions."""
import re
from private_ai.mathematics.mathematical_intelligence import calculate
def infer(data):
    if not isinstance(data,dict): raise ValueError("Expected object")
    def literal(s):
        if not isinstance(s,str) or not re.fullmatch(r"!?[A-Za-z][A-Za-z0-9_]{0,63}",s): raise ValueError("Invalid proposition")
        return s
    premises,rules,checks=data.get("premises",[]),data.get("rules",[]),data.get("math_checks",[])
    if not all(isinstance(v,list) for v in (premises,rules,checks)) or len(premises)>100 or len(rules)>100 or len(checks)>10: raise ValueError("Input limits exceeded")
    known=set(map(literal,premises)); trace=[]; normalized=[]
    for rule in rules:
        if not isinstance(rule,dict) or not isinstance(rule.get("if"),list) or not 1<=len(rule["if"])<=10: raise ValueError("Invalid rule")
        normalized.append((set(map(literal,rule["if"])),literal(rule.get("then"))))
    for check in checks:
        if not isinstance(check,dict): raise ValueError("Invalid math check")
        atom=literal(check.get("atom"))
        if atom.startswith("!"): raise ValueError("Math atom must be positive")
        left=calculate(check.get("left"),"simplify"); right=calculate(check.get("right"),"simplify")
        fact=atom if left==right else "!"+atom
        known.add(fact); trace.append({"math":fact,"left":left,"right":right})
    for _ in range(len(normalized)+1):
        changed=False
        for conditions,conclusion in normalized:
            if conditions<=known and conclusion not in known:
                known.add(conclusion); trace.append({"if":sorted(conditions),"then":conclusion}); changed=True
        if not changed: break
    contradictions=sorted(v for v in known if not v.startswith("!") and "!"+v in known)
    goal=data.get("goal")
    if goal is not None: literal(goal)
    opposite=("!"+goal if not goal.startswith("!") else goal[1:]) if goal else None
    status=("both" if goal in known and opposite in known else "supported" if goal in known else "opposed" if opposite in known else "unknown") if goal else "not_requested"
    return {"facts":sorted(known),"trace":trace,"contradictions":contradictions,"goal_status":status}
