"""Inert target inventory. Catalog entries never grant execution authority."""
_GROUPS = """General intelligence|Understanding,Reasoning,Logic,Analysis,Decision-making,Comparison,Classification,Interpretation,Problem-solving,Summarization
Self-learning|Knowledge acquisition,Skill acquisition,Observation,Experience-based learning,Feedback learning,Procedural learning,Knowledge extraction,Validation,Practice,Retention
Self-improvement|Performance analysis,Weakness detection,Capability expansion,Optimization,Benchmarking,Skill refinement,Method improvement,Resource optimization,Evaluation,Regression prevention
Self-correction|Error detection,Fact-checking,Contradiction detection,Hallucination reduction,Code correction,Knowledge correction,Calculation correction,Recovery,Verification,Correction history
Memory intelligence|Short-term memory,Long-term memory,Shared memory,Private notes,Conversation recall,Semantic retrieval,Context management,Memory classification,Retention,Memory correction
Planning intelligence|Task planning,Project planning,Scheduling,Prioritization,Dependency analysis,Resource planning,Milestone management,Risk assessment,Alternative planning,Progress evaluation
Multi-agent intelligence|Delegation,Collaboration,Peer communication,Mutual review,Task distribution,Specialist routing,Conflict resolution,Coordination,Bounded autonomous workflows,Result consolidation
Research intelligence|Internet research,Technical research,Academic research,Source verification,Evidence collection,Comparative research,Literature review,Report writing,Research classification,Knowledge synthesis
Plugin intelligence|Plugin discovery,Compatibility analysis,License verification,Security scanning,Controlled installation,Configuration,Testing,Updates,Revocation,Rollback
Skill management|Skill discovery,Skill creation,Skill import,Skill export,Classification,Versioning,Testing,Registration,Activation,Retirement
MCP intelligence|Server discovery,Tool registration,Schema validation,Permission management,Tool routing,Execution,Result validation,Isolation,Monitoring,Connection recovery
Conversational intelligence|Natural conversation,Contextual replies,Question understanding,Instruction understanding,Intent detection,Clarification,Conversation continuity,Summarization,Dialogue management,Response adaptation
Voice intelligence|Speech recognition,Speech synthesis,Real-time conversation,Voice interruption,Wake-word detection,Noise reduction,Voice activity detection,Pronunciation,Adjustable speech speed,Authorized voice cloning
Language intelligence|English,Bengali,Hindi,Multilingual translation,Grammar correction,Vocabulary,Bilingual explanations,Technical terminology,Language detection,Writing improvement
Programming intelligence|Python,JavaScript,TypeScript,HTML,CSS,PHP,SQL,C,C++,Rust
Advanced programming|Java,Kotlin,Swift,Go,C#,Bash,PowerShell,R,Lua,Assembly fundamentals
Software engineering|Requirements analysis,Architecture,Frontend development,Backend development,API development,Database design,Desktop development,Mobile development,Refactoring,Documentation
Testing and debugging|Unit testing,Integration testing,Browser testing,Regression testing,Performance testing,Security testing,Error reproduction,Root-cause analysis,Debugging,Test automation
GitHub intelligence|Repository management,Commits,Branches,Merging,Pull requests,Issue management,CI/CD,Code review,Version control,Release management
DevOps intelligence|Docker,Local deployment,Server configuration,Dependency management,Environment management,Service monitoring,Build automation,Installation,Software updates,Rollback
Computer operation|Application control,File management,Folder management,Keyboard automation,Mouse automation,Screen interpretation,Browser control,System monitoring,Authorized command execution,Task automation
Computer technician|Windows troubleshooting,Linux troubleshooting,macOS troubleshooting,Hardware diagnostics,Driver diagnostics,Software repair,Network troubleshooting,Storage diagnostics,Performance optimization,Error-log analysis
Hardware intelligence|CPU detection,GPU detection,NPU detection,TPU compatibility,RAM analysis,Storage analysis,Temperature monitoring,Hardware benchmarking,Resource allocation,Model optimization
Cybersecurity intelligence|Vulnerability analysis,Authorized security testing,Authentication security,Permission auditing,Dependency scanning,Malware detection,Encryption,Network security,Incident analysis,Security reporting
Data recovery and forensics|Authorized file recovery,Deleted-file analysis,Disk-image analysis,Metadata examination,File integrity verification,Evidence hashing,File classification,Image forensics,Video forensics,Forensic reporting
Image intelligence|Image generation,Upscaling,Restoration,Compression,Background removal,Colour correction,Object segmentation,Generative expansion,Authorized watermark editing,Metadata editing
Video intelligence|Video generation,Image-to-video,Video upscaling,Restoration,Compression,Frame interpolation,Colour grading,Video editing,Authorized face replacement,Video analysis
Audio intelligence|Audio generation,Audio restoration,Noise removal,Audio enhancement,Speech separation,Audio editing,Transcription,Sound effects,Audio mixing,Authorized voice synthesis
Music intelligence|Original music composition,Melody generation,Rhythm generation,Beat creation,Instrument arrangement,Audio mastering,Original DJ transitions,Music analysis,Tempo detection,Music production
Creative intelligence|Graphic design,Poster design,Logo design,UI/UX design,Illustration,3D visualization,Animation,Story writing,Screenplay writing,Educational media design
Document intelligence|PDF creation,Word creation,Excel creation,PowerPoint creation,OCR,Document analysis,Document summarization,Document translation,Formatting,Document conversion
Mathematical intelligence|Arithmetic,Algebra,Geometry,Trigonometry,Calculus,Statistics,Probability,Numerical methods,Financial mathematics,Mathematical verification
Data intelligence|Data collection,Cleaning,Classification,Transformation,Visualization,Statistical analysis,Database querying,Reporting,Pattern detection,Forecasting
Business intelligence|Business planning,Accounting assistance,Budgeting,Financial analysis,Inventory management,Market research,Project costing,Investment analysis,Report preparation,Business process analysis
Teaching intelligence|Simple explanation,Storytelling,Demonstrations,Step-by-step teaching,Visual teaching,Project-based teaching,Game-based teaching,Experimental teaching,Professional training,Research-based teaching
Age-adaptive education|Early childhood,Children,Preteens,Teenagers,Young adults,Adults,Older adults,Universal all-age education,Accessible education,Personalized education
Educational development|Curriculum creation,Textbook writing,Study notes,Lesson planning,Educational videos,Worksheets,Question papers,Answer explanations,Examinations,Learning assessment
Automation intelligence|Scheduled tasks,Recurring workflows,Event-triggered tasks,Background processing,Notifications,Task monitoring,Cancellation,Retry management,Workflow recovery,Result reporting
System management|Local AI model management,Configuration,Storage management,Backup,Restoration,Integrity checking,Resource monitoring,Service recovery,Maintenance,Version management
Administration and governance|Admin communication,Requirement submission,Research approval,Implementation approval,Permission enforcement,Audit logging,Update verification,Activation control,Emergency stopping,Rollback management"""


def target_catalog():
    """Return fresh descriptive records, not installed skill or permission records."""
    departments = []
    for number, line in enumerate(_GROUPS.splitlines(), 1):
        name, skills = line.split("|", 1)
        department_id = f"D{number:02d}"
        departments.append({"id": department_id, "name": name, "skills": [
            {"id": f"{department_id}-S{i:02d}", "name": skill,
             "status": "planned", "execution_authorized": False}
            for i, skill in enumerate(skills.split(","), 1)]})
    return {"schema_version": 1, "departments": departments,
            "department_count": len(departments),
            "target_entry_count": sum(len(d["skills"]) for d in departments),
            "runtime_acceptance_verified": False, "execution_authorized": False}
