# 🦅 Kuntur

*El cóndor que ve desde lo alto lo que nadie ve abajo.*

Agente de reconocimiento para **tu laboratorio**, con IA local. Encuentra servicios, propone qué puede ser vulnerable y te entrega un informe con un plan de hardening. **No explota nada.**

Python 3.9 o superior, sin librerías extra. Necesita `nmap` y, si querés hipótesis, LM Studio u Ollama con un modelo cargado.

## Uso

1. Copiá el ejemplo y anotá la IP de tu máquina de práctica:

```bash
cp alcance.ejemplo.json alcance.json
```

2. En LM Studio, cargá un modelo e iniciá el servidor local (puerto 1234).

3. Ejecutalo:

```bash
python3 kuntur.py 192.168.56.101
```

Con `--sin-ia` entrega solo los hechos y el plan. Los resultados quedan en `informes/`, y cada acción en `registro.jsonl`.

## El equipo

| Agente | Qué hace | ¿Usa IA? |
|---|---|---|
| Explorador | Elige el próximo escaneo de un menú cerrado | Sí |
| Analista | Propone hipótesis y cómo detectarlas y corregirlas | Sí |
| Verificador | Descarta lo que no cite evidencia real | No |
| Reparador | Arma el plan y el script de hardening | No |
| Redactor | Escribe el informe | No |

## Las barreras

- Solo acepta IP privadas incluidas en `alcance.json`, y lo comprueba dos veces.
- Muestra el comando exacto y espera tu confirmación. Enter significa no.
- La IA nunca escribe comandos: elige de una lista. Un texto trampa en el objetivo no puede cambiar eso.
- Solo habla con un modelo en tu propio equipo.

**Que una IP sea privada no la hace tuya.** La red de tu trabajo o de tu escuela también usa esas direcciones: sin permiso escrito, no se escanea.

## El script de hardening

Cuando encuentra OpenSSH, vsftpd o Apache genera un script para copiar al equipo del laboratorio. Pensado para Debian, Ubuntu y derivados.

- Sin opciones **solo muestra** los cambios. Con `--aplicar` los hace.
- Guarda una copia antes de tocar un archivo y, si la configuración de SSH o Apache no es válida, vuelve atrás. vsftpd no tiene esa comprobación previa.
- Impide que root entre por SSH con contraseña. Antes de aplicarlo, asegurate de tener otro usuario o una llave, sacá una instantánea y no cierres tu sesión.

## Limitaciones

- Las hipótesis pueden estar equivocadas. El verificador comprueba que la evidencia exista, no que la debilidad sea real.
- Los CVE que mencione la IA hay que verificarlos en [NVD](https://nvd.nist.gov).
- No crea parches de código: desde afuera no ve el programa. Si no hay parche oficial, propone apagar, aislar o reemplazar el servicio.
- No revisa puertos UDP.
- Probado con servicios reales en un contenedor y con un modelo simulado; falta probarlo con Metasploitable y un modelo real. Las versiones muy antiguas pueden rechazar algún ajuste.

## Laboratorio recomendado

Metasploitable en VirtualBox o VMware, con **red solo anfitrión**. Es vulnerable a propósito: nunca la conectes a internet.

## Pruebas

```bash
python3 -m pytest
```
