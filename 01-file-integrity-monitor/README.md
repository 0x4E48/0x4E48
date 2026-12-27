# 01 · File Integrity Monitor

Herramienta de línea de comandos que detecta archivos **modificados, nuevos o eliminados** en una carpeta comparando sus hashes SHA-256 con un estado de referencia (*baseline*). Es la idea básica detrás de herramientas como AIDE o Tripwire.

Python 3.9 o superior, sin dependencias externas.

## Uso

```bash
python3 fim.py init ./mi_carpeta --baseline baseline.json --exclude "*.log"
```

```bash
python3 fim.py check --baseline baseline.json
```

Ejemplo de salida:

```
[ELIMINADO] notas.txt
[MODIFICADO] config.ini
[NUEVO] puerta.sh

3 cambio(s) detectado(s).
```

Si los cambios son legítimos, ejecuta `init` otra vez con `--force`.

| Código de salida | Significado |
|---|---|
| 0 | Sin cambios |
| 1 | Hay cambios |
| 2 | Error o archivos que no se pudieron leer |

## Decisiones de diseño

- **Hash en lugar de fecha o tamaño:** ambos pueden conservarse al alterar un archivo; el hash cambia.
- **Lectura por bloques:** permite procesar archivos grandes con poca memoria.
- **Lo ilegible no se marca como eliminado:** se informa como error para no dar una conclusión falsa.
- **Enlaces simbólicos:** se vigila su destino, sin seguirlos.
- **Nombres escapados:** un nombre con caracteres de control no puede manipular la terminal.

## Limitaciones

- La baseline no está firmada. Quien pueda modificarla puede ocultar cambios: guárdala en otro equipo o en un medio de solo lectura.
- Compara cuando se ejecuta; no vigila en tiempo real.
- No detecta cambios de permisos ni de propietario.
- No indica quién hizo el cambio, y la baseline debe crearse con el sistema en un estado confiable.

## Pruebas

```bash
python3 -m pytest
```
