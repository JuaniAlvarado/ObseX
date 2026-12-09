/* Lanzador de ObseX para Windows.
   Abre la aplicación con el Python que viene en la carpeta "runtime", sin consola.
   - Una sola instancia a la vez.
   - Si falta "runtime" (por ejemplo, si se abrió desde adentro del .zip), lo explica.
   - Si la aplicación termina con error, avisa dónde está el registro.
   Se compila desde Linux con zig (ver construir.sh). */
#define UNICODE
#define _UNICODE
#include <windows.h>

#define MAXP 4096

/* Devuelve lo que sigue al nombre del programa en la línea de comandos (los argumentos). */
static const wchar_t *argumentos(void) {
    const wchar_t *p = GetCommandLineW();
    if (*p == L'"') { p++; while (*p && *p != L'"') p++; if (*p) p++; }
    else { while (*p && *p != L' ' && *p != L'\t') p++; }
    while (*p == L' ' || *p == L'\t') p++;
    return p;
}

int WINAPI WinMain(HINSTANCE hInst, HINSTANCE hPrev, LPSTR lpCmd, int nShow) {
    static wchar_t dir[MAXP], py[MAXP + 64], guion[MAXP + 64], cmd[3 * MAXP];
    (void)hInst; (void)hPrev; (void)lpCmd; (void)nShow;

    DWORD len = GetModuleFileNameW(NULL, dir, MAXP - 1);
    while (len > 0 && dir[len - 1] != L'\\' && dir[len - 1] != L'/') len--;
    dir[len] = 0;                                   /* queda con la barra final */

    HANDLE unica = CreateMutexW(NULL, TRUE, L"Local\\ObseX_PC_instancia_unica");
    if (unica != NULL && GetLastError() == ERROR_ALREADY_EXISTS) {
        MessageBoxW(NULL, L"ObseX ya está abierto.\n\nBuscá su ventana en la barra de tareas.", L"ObseX", MB_OK | MB_ICONINFORMATION);
        return 0;
    }

    lstrcpyW(py, dir);    lstrcatW(py, L"runtime\\pythonw.exe");
    lstrcpyW(guion, dir); lstrcatW(guion, L"obsex_pc.py");
    if (GetFileAttributesW(py) == INVALID_FILE_ATTRIBUTES || GetFileAttributesW(guion) == INVALID_FILE_ATTRIBUTES) {
        MessageBoxW(NULL,
            L"A ObseX.exe le faltan los archivos que van a su lado (la carpeta \"runtime\" y el resto).\n\n"
            L"Si lo abriste desde adentro del archivo .zip, primero descomprimilo completo: "
            L"clic derecho sobre el .zip, \"Extraer todo\", y abrí ObseX.exe desde la carpeta que queda.",
            L"ObseX", MB_OK | MB_ICONERROR);
        return 2;
    }

    lstrcpyW(cmd, L"\""); lstrcatW(cmd, py); lstrcatW(cmd, L"\" -I \""); lstrcatW(cmd, guion); lstrcatW(cmd, L"\" ");
    if (lstrlenW(argumentos()) < MAXP) lstrcatW(cmd, argumentos());

    STARTUPINFOW si; PROCESS_INFORMATION pi;
    ZeroMemory(&si, sizeof(si)); si.cb = sizeof(si); ZeroMemory(&pi, sizeof(pi));
    if (!CreateProcessW(py, cmd, NULL, NULL, FALSE, 0, NULL, dir, &si, &pi)) {
        MessageBoxW(NULL, L"No se pudo iniciar ObseX.", L"ObseX", MB_OK | MB_ICONERROR);
        return 3;
    }
    WaitForSingleObject(pi.hProcess, INFINITE);
    DWORD codigo = 0;
    GetExitCodeProcess(pi.hProcess, &codigo);
    CloseHandle(pi.hProcess); CloseHandle(pi.hThread);
    if (codigo != 0) {
        MessageBoxW(NULL,
            L"ObseX se cerró con un error.\n\nEl detalle está en el archivo \"obsex.log\", dentro de la carpeta \"datos\" de ObseX.",
            L"ObseX", MB_OK | MB_ICONERROR);
    }
    return (int)codigo;
}
