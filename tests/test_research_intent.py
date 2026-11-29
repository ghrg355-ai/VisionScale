import pytest
from private_ai.research.research_intent import suggest_intent

@pytest.mark.parametrize("message,command,topic",[
    ("Research image restoration","research","image restoration"),
    ("Search the internet for GPU benchmarks","research","GPU benchmarks"),
    ("গবেষণা করুন ছবি পুনরুদ্ধার","research","ছবি পুনরুদ্ধার"),
    ("স্কিল উন্নয়নের জন্য গবেষণা করুন ভিডিও","skill-research","ভিডিও"),
    ("Search stored knowledge for compression","knowledge","compression"),
    ("/research compression","research","compression"),
])
def test_intent(message,command,topic):
    result=suggest_intent(message)
    assert result["command"]==command
    assert result["topic"]==topic
    assert result["confirmation_required"] is True

@pytest.mark.parametrize("message",[
    "Do not research this","What does research mean?",
    "He said research compression","/unknown topic","Research\ncompression",
])
def test_no_intent(message):
    assert suggest_intent(message) is None
