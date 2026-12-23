# OS-inspired concurrency model

FastAPI/asyncio handles independent requests. Blocking upstream DNS I/O is moved to the event loop executor and wrapped in a timeout. The simulator bounds in-flight tasks with a semaphore. Cache mutations use an asyncio lock. This is not a custom kernel scheduler; worker metrics distinguish configured concurrency from measured OS threads.
