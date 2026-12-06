---
id: sdk
name: SDK terminology: software on heterogeneous embedded and PC systems
kind: knowledge
description: A glossary of generally known terms for building an SDK or runtime that runs on microcontrollers, microprocessors and PCs, often with accelerators, and the design questions such systems raise.
part schema: The types Term and Question and their statuses.
part content: The glossary: about 145 terms in twelve sections, from API layering to the design process.
part questions: Design questions that most SDKs for heterogeneous systems have to answer, left open.
---
Use the glossary to agree on words before writing requirements, and to learn or check the common vocabulary of SDK and
runtime design for embedded and PC systems. Every term comes in as Proposed: read it, change the wording to your
project's meaning, and set it to Approved, or Deprecated when the project should not use the word.

The folder Diagrams holds a concept map of each glossary section: how its terms relate. In a concept map, read each
link from the upper term to the lower one: "Mutex prevents Race condition". The links are of the type relates to, with
the relation as their label.

The design questions are a checklist, not answers: each is Open. To answer one, import the IBIS template as well,
add its options and arguments, and record the decision in an ADR.

The definitions are short and general. Standards and methods are named only where they are widely known; their names
belong to their owners.

## content TERM: Glossary/API and layering
- **API (application programming interface)**: The set of functions, types and rules through which other software uses a library or system, without depending on how it is built inside.
- **ABI (application binary interface)**: The binary-level contract between compiled pieces of code: calling convention, data layout, symbol names. Code built against one ABI runs with any library that keeps it.
- **Public API**: The part of an interface that users may rely on and that is kept stable between versions.
- **Internal API**: An interface used only inside the product. It may change at any time, so users must not depend on it.
- **SDK (software development kit)**: Libraries, headers, tools, documentation and samples that let developers build software for a platform or product.
- **Runtime**: The software that runs alongside an application and provides services it needs while it executes, such as memory management, scheduling or device access.
- **Layered architecture**: A structure in which each layer uses only the layer below it, so a lower layer can be replaced without changing the ones above.
- **Facade**: A simple interface placed in front of a complex subsystem, so that common tasks need only a few calls.
- **Opaque handle**: A reference to an object whose contents the caller cannot see, so the library can change the object's layout without breaking callers.
- **Language binding**: A layer that makes a library written in one programming language usable from another.
- **Platform abstraction layer**: Code that hides differences between operating systems or boards behind one interface, so the rest of the product is written once.
- **Plug-in**: A module loaded into a host program through a defined interface, to add functions without changing the host.
> SDK (software development kit) | ships | API (application programming interface)
> SDK (software development kit) | can include | Runtime
> Public API | is part of | API (application programming interface)
> Internal API | is part of | API (application programming interface)
> ABI (application binary interface) | is the binary-level counterpart of | API (application programming interface)
> Opaque handle | keeps stable | ABI (application binary interface)
> Facade | can form | Public API
> Language binding | makes usable from another language | Public API
> Platform abstraction layer | is a layer of | Layered architecture
> Plug-in | is loaded through a defined | API (application programming interface)
> Runtime | can follow | Layered architecture

## content TERM: Glossary/Data and memory
- **Buffer**: A region of memory that holds data while it moves between producers and consumers.
- **Zero-copy**: Passing data between components by sharing the memory that holds it instead of copying it.
- **Static allocation**: Reserving all memory at build time or at start-up, so its use is known in advance and cannot run out later.
- **Dynamic allocation**: Reserving memory while the program runs, as it is needed, and releasing it afterwards.
- **Memory pool**: A set of equally sized blocks reserved in advance, from which a program takes and returns blocks quickly and predictably.
- **Heap fragmentation**: Free memory split into many small pieces, so that a large request fails although enough memory is free in total.
- **Memory leak**: Memory that a program reserves and never releases, so the free memory shrinks over time.
- **Alignment**: The requirement that data starts at an address that is a multiple of a given size; hardware may be slower or fail on misaligned data.
- **Endianness**: The order in which the bytes of a multi-byte value are stored: most significant byte first (big-endian) or last (little-endian).
- **Ownership**: Which part of the code is responsible for releasing a resource. Clear ownership prevents leaks and double releases.
- **Lifetime**: The period during which an object or resource exists and may be used.
- **DMA (direct memory access)**: Hardware that moves data between memory and devices without the processor copying each byte.
- **Cache coherence**: Keeping copies of the same data in several caches consistent, so that every processor sees the latest value.
- **Memory-mapped I/O**: Controlling a device by reading and writing addresses that are connected to its registers instead of to memory.
- **Shared memory**: Memory that several processors or processes can access, used to exchange data without copying.
> Zero-copy | shares instead of copying | Buffer
> Shared memory | enables | Zero-copy
> Static allocation | contrasts with | Dynamic allocation
> Dynamic allocation | can cause | Heap fragmentation
> Dynamic allocation | can cause | Memory leak
> Memory pool | avoids | Heap fragmentation
> Ownership | prevents | Memory leak
> Ownership | decides the end of | Lifetime
> Alignment | applies to | Buffer
> Endianness | orders the bytes in | Buffer
> DMA (direct memory access) | fills or empties | Buffer
> DMA (direct memory access) | needs care for | Cache coherence
> Cache coherence | matters for | Shared memory
> Memory-mapped I/O | is often used to set up | DMA (direct memory access)

## content TERM: Glossary/Dataflow graphs
- **Dataflow graph**: A description of a computation as nodes that process data and edges that carry data between them.
- **Node**: One processing step in a dataflow graph, with inputs and outputs.
- **Edge**: A connection that carries data from an output of one node to an input of another.
- **Port**: A named input or output of a node, with the kind of data it accepts or produces.
- **Pipeline**: A chain of processing steps in which each step's output is the next step's input, so that steps can work on different items at the same time.
- **Topological order**: An order of the nodes of a graph without cycles in which every node comes after all nodes it depends on.
- **Back-pressure**: A signal from a slow consumer that makes producers slow down, instead of letting queues grow without limit.
- **Stream**: A sequence of data items processed as they arrive, rather than all at once.
- **Batch**: A group of data items processed together, often to use the hardware more efficiently.
- **Graph compilation**: Turning a dataflow graph into an execution plan for given hardware, for example by merging nodes and assigning them to processors.
> Dataflow graph | is made of | Node
> Dataflow graph | is made of | Edge
> Node | has | Port
> Edge | connects | Port
> Pipeline | is a chain-shaped | Dataflow graph
> Topological order | orders | Node
> Back-pressure | flows back along | Edge
> Stream | flows through | Pipeline
> Batch | groups items of | Stream
> Graph compilation | plans the execution of | Dataflow graph

## content TERM: Glossary/Execution and concurrency
- **Thread**: A sequence of instructions that the system schedules independently, sharing memory with other threads of the same process.
- **Task**: A unit of work that a scheduler runs; on a real-time operating system, often the equivalent of a thread.
- **Process**: A running program with its own memory space, separated from other processes by the operating system.
- **Interrupt**: A hardware or software signal that makes the processor stop its current work to handle an event.
- **Interrupt service routine (ISR)**: The function that runs when an interrupt occurs. It should be short and must not block.
- **RTOS (real-time operating system)**: An operating system that schedules tasks so that their timing can be predicted and deadlines met.
- **Bare metal**: Software that runs directly on the hardware without an operating system.
- **Scheduler**: The part of a system that decides which task or thread runs next and for how long.
- **Hard real-time**: Timing in which a missed deadline counts as a failure of the system.
- **Soft real-time**: Timing in which missed deadlines lower the quality of the result but are tolerated.
- **Race condition**: A fault in which the result depends on the timing or order of concurrent operations.
- **Mutex**: A lock that only one thread can hold at a time, used to protect shared data.
- **Semaphore**: A counter that controls access to a limited number of resources and lets threads signal each other.
- **Deadlock**: A state in which two or more threads wait for each other forever, each holding something the other needs.
- **Priority inversion**: A high-priority task waiting for a low-priority task that holds a resource, while medium-priority tasks keep the low-priority one from running.
- **Lock-free**: A concurrent algorithm that ensures some thread always makes progress, without using locks.
- **Event loop**: A loop that waits for events and calls the code registered for each one.
- **Callback**: A function passed to other code to be called later, for example when an operation completes.
- **Asynchronous call**: A call that returns before the work is done; the result arrives later, for example through a callback.
- **Watchdog**: A timer that resets or alerts the system unless the software restarts it regularly, to recover from hangs.
> Thread | runs inside | Process
> Task | is often the equivalent of | Thread
> Scheduler | decides which runs | Thread
> Scheduler | runs | Task
> RTOS (real-time operating system) | provides | Scheduler
> Bare metal | runs without | RTOS (real-time operating system)
> RTOS (real-time operating system) | supports | Hard real-time
> Soft real-time | is less strict than | Hard real-time
> Interrupt service routine (ISR) | handles | Interrupt
> Mutex | prevents | Race condition
> Semaphore | is a counting relative of | Mutex
> Mutex | can lead to | Deadlock
> Mutex | can cause | Priority inversion
> Lock-free | avoids | Mutex
> Event loop | calls | Callback
> Asynchronous call | reports through | Callback
> Watchdog | detects a hung | Task

## content TERM: Glossary/Hardware and backends
- **Heterogeneous system**: A system that combines different kinds of processors, such as general-purpose cores, DSPs, GPUs or other accelerators.
- **MCU (microcontroller unit)**: A small computer on one chip with processor, memory and peripherals, usually without a memory management unit; often runs bare metal or an RTOS.
- **MPU (microprocessor unit)**: A processor that usually relies on external memory and runs a full operating system. (In other contexts MPU also means memory protection unit.)
- **SoC (system on a chip)**: A chip that combines processors, memory interfaces, accelerators and peripherals.
- **Accelerator**: Hardware designed to run a particular kind of computation faster or with less energy than a general-purpose processor.
- **DSP (digital signal processor)**: A processor optimised for repeated arithmetic on streams of samples, such as filters.
- **GPU (graphics processing unit)**: A processor with many parallel cores, used for graphics and for other highly parallel computation.
- **NPU (neural processing unit)**: An accelerator designed for the arithmetic of neural networks.
- **Backend**: An implementation of an interface for one kind of hardware or platform, chosen at build time or at run time.
- **Offloading**: Moving part of a computation from the main processor to an accelerator or another processor.
- **Fallback**: The path used when the preferred one is not available, for example running on the main processor when no accelerator is present.
- **HAL (hardware abstraction layer)**: Code that gives higher layers one interface to different hardware of the same kind.
- **Device driver**: Software that controls a hardware device and offers its functions to the operating system or the application.
- **BSP (board support package)**: The code needed to run software on one particular board: start-up, clocks, memory layout and drivers.
- **Cross-compilation**: Building software on one kind of machine for a different kind of machine.
- **Toolchain**: The set of tools that turn source code into a program for a target: compiler, assembler, linker and related tools.
- **Peripheral**: A hardware unit attached to a processor, such as a timer, a serial port or a sensor interface.
> Heterogeneous system | combines | Accelerator
> Heterogeneous system | can be built on | SoC (system on a chip)
> SoC (system on a chip) | contains | Accelerator
> SoC (system on a chip) | contains | Peripheral
> DSP (digital signal processor) | is a kind of | Accelerator
> GPU (graphics processing unit) | is a kind of | Accelerator
> NPU (neural processing unit) | is a kind of | Accelerator
> MCU (microcontroller unit) | contains | Peripheral
> MPU (microprocessor unit) | differs from | MCU (microcontroller unit)
> Backend | implements the interface for | Accelerator
> Offloading | moves work to | Accelerator
> Fallback | is used when there is no | Accelerator
> HAL (hardware abstraction layer) | gives one interface to | Peripheral
> Device driver | controls | Peripheral
> BSP (board support package) | contains | Device driver
> Cross-compilation | uses | Toolchain
> Toolchain | builds programs for | MCU (microcontroller unit)

## content TERM: Glossary/Interfaces, schemas and versions
- **Semantic versioning**: A version scheme MAJOR.MINOR.PATCH in which a major change breaks compatibility, a minor one adds features compatibly, and a patch fixes bugs.
- **Backward compatibility**: A newer version still works with clients, data or configurations made for an older one.
- **Forward compatibility**: An older version still accepts data or messages made by a newer one, usually by ignoring what it does not know.
- **Breaking change**: A change that makes existing clients fail to build or to behave as before.
- **Deprecation**: Marking a feature as still available but to be removed, so that users have time to move away from it.
- **Schema**: A formal description of the structure of data: fields, types and constraints.
- **Serialization**: Turning data in memory into a sequence of bytes for storage or transfer; deserialization is the reverse.
- **IDL (interface definition language)**: A language for describing interfaces independently of any programming language, from which code can be generated.
- **Configuration**: Settings chosen when software is built, installed or started, which change its behaviour without changing its code.
- **Feature flag**: A setting that turns a feature on or off without changing the code.
> Semantic versioning | marks with a major version | Breaking change
> Breaking change | breaks | Backward compatibility
> Forward compatibility | is the reverse of | Backward compatibility
> Deprecation | comes before | Breaking change
> Serialization | follows | Schema
> IDL (interface definition language) | can define | Schema
> Feature flag | is a kind of | Configuration
> Configuration | is checked against | Schema

## content TERM: Glossary/Clients and integration
- **Client**: A program or component that uses the services of another, the server or library.
- **Host application**: The application into which a library or SDK is built and from which it is called.
- **Sample application**: A small program shipped with an SDK to show how to use it.
- **Integration**: Making separately built components work together in one product.
- **Dependency**: A component that another component needs in order to build or run.
- **Static linking**: Copying the code of libraries into the program when it is built.
- **Dynamic linking**: Loading libraries when the program starts or runs, so that several programs can share them and they can be updated separately.
> Host application | is a kind of | Client
> Sample application | is a small example of | Client
> Host application | needs | Dependency
> Integration | brings together | Dependency
> Static linking | includes | Dependency
> Dynamic linking | loads | Dependency

## content TERM: Glossary/Validation and contracts
- **Input validation**: Checking data received from outside before using it, and rejecting what does not meet the expected form.
- **Precondition**: A condition that must hold before a function is called; the caller is responsible for it.
- **Postcondition**: A condition that a function guarantees after it returns, when its preconditions held.
- **Invariant**: A condition that stays true throughout the life of an object or system.
- **Assertion**: A check in the code of a condition the programmer believes always holds; a failed assertion reveals a bug.
- **Design by contract**: Specifying software components by their preconditions, postconditions and invariants.
- **Undefined behaviour**: An operation whose result a language standard does not define, so that anything may happen.
- **Coding standard**: A set of rules for writing code in one language, for safety, security or consistency; MISRA C is a widely used example for C in safety-related systems.
- **Static analysis**: Examining source code without running it, to find defects or violations of rules.
> Design by contract | specifies with | Precondition
> Design by contract | specifies with | Postcondition
> Design by contract | specifies with | Invariant
> Assertion | checks | Invariant
> Assertion | can check | Precondition
> Input validation | prevents | Undefined behaviour
> Coding standard | forbids constructs with | Undefined behaviour
> Static analysis | checks code against | Coding standard

## content TERM: Glossary/Errors and observability
- **Error code**: A value returned by a function to report whether it succeeded and, if not, why.
- **Exception**: A language mechanism that interrupts normal flow to report an error to a handler further up the call chain.
- **Fail-safe**: Designed so that a failure leads to a safe state.
- **Graceful degradation**: Continuing to work with reduced function or quality when part of the system fails.
- **Fault tolerance**: The ability to keep working correctly despite faults in some components.
- **Logging**: Recording events as the software runs, for later diagnosis.
- **Log level**: The importance of a log message, such as error, warning, information or debug, used to filter what is recorded.
- **Tracing**: Recording the path and timing of operations through a system, often across components.
- **Metric**: A number measured over time that describes the state or behaviour of a system, such as queue length or error rate.
- **Telemetry**: Collecting measurements from running systems and sending them elsewhere to be analysed.
- **Observability**: How well the internal state of a system can be understood from what it outputs, such as logs, traces and metrics.
- **Crash dump**: A record of a program's memory and state at the moment it failed, for later analysis.
> Error code | is an alternative to | Exception
> Graceful degradation | is a partial form of | Fault tolerance
> Fail-safe | stops in a safe state, unlike | Graceful degradation
> Log level | filters | Logging
> Observability | builds on | Logging
> Observability | builds on | Tracing
> Observability | builds on | Metric
> Telemetry | sends | Metric
> Crash dump | adds to | Logging
> Exception | can be recorded by | Logging

## content TERM: Glossary/Performance
- **Latency**: The time from a request or input to its result.
- **Throughput**: The amount of work done per unit of time.
- **Jitter**: Variation in latency or in the timing of periodic events.
- **Footprint**: The amount of memory, storage or other resources that software uses.
- **WCET (worst-case execution time)**: The longest time a piece of code can take on given hardware, needed to prove that real-time deadlines are met.
- **Profiling**: Measuring where a program spends its time or memory while it runs.
- **Benchmark**: A standard workload run to measure and compare performance.
- **Bottleneck**: The part of a system or process with the least capacity, which limits the performance or output of the whole.
- **Power budget**: The amount of electrical power or energy a system may use, which limits what it can compute.
- **Determinism**: Producing the same output and timing for the same input, every time.
> Jitter | is variation in | Latency
> Throughput | is often traded against | Latency
> WCET (worst-case execution time) | bounds | Latency
> Determinism | keeps small | Jitter
> Profiling | finds | Bottleneck
> Profiling | measures | Footprint
> Bottleneck | limits | Throughput
> Benchmark | measures | Throughput
> Power budget | limits | Throughput

## content TERM: Glossary/Testing
- **Unit test**: A test of one small part of the code, such as a function, apart from the rest.
- **Integration test**: A test of several components working together.
- **System test**: A test of the complete product against its requirements.
- **Regression test**: A test run again after a change to check that what worked before still works.
- **Test double**: A replacement for a real component in a test; mocks, stubs and fakes are kinds of test doubles.
- **HIL (hardware-in-the-loop)**: Testing embedded software on its real hardware connected to a simulated environment.
- **Simulator**: Software that models the behaviour of hardware or an environment, so that code can be tested without it.
- **Emulator**: Software or hardware that imitates another system closely enough to run that system's programs unchanged.
- **Fuzzing**: Testing with large amounts of generated, often malformed input, to find crashes and security faults.
- **Code coverage**: The share of code that tests execute, such as statements or branches.
- **Continuous integration**: Building and testing every change automatically as soon as it is shared.
- **Test vector**: A defined input together with the output it must produce.
> Integration test | builds on | Unit test
> System test | builds on | Integration test
> Regression test | reruns tests such as | Unit test
> Continuous integration | runs | Regression test
> Continuous integration | can run | Fuzzing
> Test double | replaces components in | Unit test
> Test vector | defines input and output for | Unit test
> Code coverage | measures the reach of | Unit test
> HIL (hardware-in-the-loop) | is a way to run | System test
> HIL (hardware-in-the-loop) | uses | Simulator
> Emulator | imitates more closely than | Simulator

## content TERM: Glossary/Design process
- **Requirement**: A statement of something a product must do or a quality it must have, specific enough to be checked.
- **Architecture decision record (ADR)**: A short document that records one design decision: its context, the options considered, the choice and its consequences.
- **Trade-off**: Gaining more of one thing at the cost of less of another, such as speed against memory or cost against quality.
- **Prototype**: An early, partial version built to learn or to show an idea, not meant for production.
- **Spike**: A short, time-limited piece of work to answer a technical question or reduce uncertainty.
- **Technical debt**: The future cost of choosing a quick solution now instead of a better one that would take longer.
- **Design review**: A meeting or process in which others examine a design before it is built.
- **Traceability**: Being able to follow the links from a need to its requirements, design, code and tests, and back.
- **Portability**: How easily software can be moved to another platform.
- **Maintainability**: How easily software can be changed to fix faults, improve it or adapt it.
- **Reference implementation**: An implementation that shows the intended behaviour of a specification, used to check other implementations.
> Architecture decision record (ADR) | records | Trade-off
> Design review | examines | Architecture decision record (ADR)
> Spike | informs | Architecture decision record (ADR)
> Prototype | is shown in | Design review
> Traceability | follows links from | Requirement
> Requirement | can demand | Portability
> Requirement | can demand | Maintainability
> Technical debt | lowers | Maintainability
> Reference implementation | shows the intended behaviour of | Requirement

## questions QUESTION: Design questions
- **May the SDK allocate memory dynamically after start-up?**: Static allocation makes memory use predictable; dynamic allocation is flexible but can fragment the heap and fail late.
- **How does the API report errors: return codes, exceptions or both?**: The choice affects bindings to other languages, code size and how errors cross layers.
- **Which calls block, and which complete asynchronously?**: Blocking calls are simpler to use; asynchronous calls keep the caller free but need callbacks, events or polling.
- **Which part of the interface is public and kept stable, and which is internal?**: A smaller public API is easier to keep compatible.
- **How is compatibility kept between versions?**: For example semantic versioning, a stable ABI, deprecation periods and versioned data formats.
- **Where does data stay when it moves between processors: copied or shared?**: Zero-copy saves time and memory but needs agreements on ownership, alignment and cache coherence.
- **Which work runs on accelerators, and what happens when none is present?**: A fallback on the main processor keeps the product working on more hardware.
- **Which threading model does the SDK assume or provide?**: Who creates threads or tasks, which calls are thread-safe, and which may run in an interrupt.
- **How is the SDK tested without the target hardware?**: Simulators, emulators, test doubles and host builds, compared with hardware-in-the-loop tests.
- **How much logging and tracing remains in release builds?**: Diagnosis in the field against code size, speed and the data that leaves the device.
- **In which language is the stable interface written?**: A C interface is easy to bind from many languages; other languages offer richer types.
- **How are resources released when the host application shuts down or fails?**: Ownership and lifetime rules, and what happens after an error.
