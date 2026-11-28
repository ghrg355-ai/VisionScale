"""Real antivirus regression using the standard harmless EICAR test string."""
from backend.services.malware_scan import scan
def main():
    import base64
    fixture=base64.b64decode("WDVPIVAlQEFQWzRcUFpYNTQoUF4pN0NDKTd9JEVJQ0FSLVNUQU5EQVJELUFOVElWSVJVUy1URVNULUZJTEUhJEgrSCo=")
    assert scan(b"VisionScale harmless document")=="clean"
    assert scan(fixture)=="blocked"
if __name__=="__main__": main()
