# UE mock headers

Hand-written stand-ins for the Unreal headers this project uses, written from knowledge of the 5.6-5.8 API. They contain no engine code.
They let clang and gcc type-check `Source/` on a machine without Unreal. **A clean run is not an Unreal compile.**

    python3 Tools/check_cpp.py              everything (cached; only changed files are compiled again)
    python3 Tools/check_cpp.py --fast UI    only files whose path contains UI, without the header, unity and link passes
    --warnings  --no-cache  --jobs N (default 3)

- `include/`: the mocks. Add a member only if it exists in the real engine, with its real signature and header. Never loosen one to make code pass.
- `mini_uht.py`: writes the `.generated.h` files and checks the common UnrealHeaderTool rules.
- `findings.md`: open points for the first real compile.
- Needs clang++ and g++. gcc is used because clang does not report locals that hide inherited members (MSVC C4458).
