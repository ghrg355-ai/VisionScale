from private_ai.research.publisher_independence import assess_independence

def source(ref, host, text):
    return {"reference":ref,"url":"https://"+host+"/report","text":text,"trusted":False}

TEXT = " ".join("word"+str(i) for i in range(40))

def test_shared_host():
    result = assess_independence([source(1,"example.com",TEXT),source(2,"example.com","Different text")])
    assert result["pairs"][0]["status"] == "possible_dependency"
    assert result["pairs"][0]["reasons"] == ["same_hostname"]

def test_republication_across_hosts():
    result = assess_independence([source(1,"example.com",TEXT),source(2,"example.org",TEXT)])
    assert result["pairs"][0]["reasons"] == ["possible_republication"]
    assert result["confirmed_independent_pairs"] == 0

def test_distinct_hosts_not_proof():
    result = assess_independence([source(1,"example.com",TEXT),source(2,"example.org","Other evidence")])
    assert result["pairs"][0]["status"] == "unknown"
    assert not result["pairs"][0]["independently_confirmed"]

def test_empty():
    assert assess_independence([])["pairs"] == []
