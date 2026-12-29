// Small Luau driver for compile checks and isolated, reviewed test chunks.
#include "luacode.h"
#include "lua.h"
#include "lualib.h"

#include <cstdlib>
#include <fstream>
#include <iostream>
#include <iterator>
#include <string>

int main(int argc, char** argv)
{
    if (argc != 3)
    {
        std::cerr << "usage: luau-check (-O0|-O1|test) file\n";
        return 2;
    }

    const std::string mode(argv[1]);
    const bool run = mode == "test";
    if (!run && mode != "-O0" && mode != "-O1")
        return 2;

    std::ifstream input(argv[2], std::ios::binary);
    if (!input)
    {
        std::cerr << "Cannot read " << argv[2] << '\n';
        return 2;
    }

    const std::string source((std::istreambuf_iterator<char>(input)), {});
    lua_CompileOptions options{};
    options.optimizationLevel = mode == "-O0" ? 0 : 1;
    options.debugLevel = 1;

    size_t size = 0;
    char* bytecode = luau_compile(source.data(), source.size(), &options, &size);
    if (!bytecode || !size)
    {
        std::free(bytecode);
        return 3;
    }
    if (bytecode[0] == 0)
    {
        std::cerr << std::string(bytecode + 1, size - 1) << '\n';
        std::free(bytecode);
        return 1;
    }
    if (!run)
    {
        std::cout << argv[2] << " " << mode << " compiled, " << size << " bytes (discarded)\n";
        std::free(bytecode);
        return 0;
    }

    lua_State* state = luaL_newstate();
    if (!state)
    {
        std::free(bytecode);
        return 3;
    }
    luaL_openlibs(state);
    luaL_sandbox(state);
    luaL_sandboxthread(state);
    int status = luau_load(state, argv[2], bytecode, size, 0);
    std::free(bytecode);
    if (status == 0)
        status = lua_pcall(state, 0, 0, 0);
    if (status != 0)
    {
        const char* message = lua_tostring(state, -1);
        std::cerr << (message ? message : "Luau execution failed") << '\n';
    }
    lua_close(state);
    return status == 0 ? 0 : 1;
}
