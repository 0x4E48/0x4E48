# Directivas de 0x4E48

- **Especialidad:** Red Team y desarrollo de agentes de IA.
- **Entorno:** Parrot OS, Kali Linux, Ollama y LM Studio.
- **Enfoque:** automatización ofensiva con IA local.
- **Filosofía:** solo laboratorio, solo autorizado, siempre ético.

La filosofía manda sobre el resto: si una idea choca con ella, se cambia la idea.

## Qué significa al construir

- **Alcance primero.** Toda herramienta que envíe tráfico a un objetivo exige una lista explícita de objetivos permitidos y se niega a salir de ella. Por defecto, solo laboratorio local.
- **La IA propone, una persona autoriza.** Ningún agente ejecuta una acción ofensiva sin confirmación. Lo que lee de un objetivo es un dato, nunca una instrucción.
- **Todo queda registrado:** qué se ejecutó, cuándo, contra qué y con qué resultado.
- **IA local por defecto.** Se usa la API de Ollama o LM Studio en `localhost`. Los datos no salen del equipo sin avisar.
- **Los hechos vienen de las herramientas, no del modelo.** Un hallazgo sin evidencia se muestra como hipótesis.
- **Cada ataque enseña su defensa:** cómo se detecta y cómo se corrige.
- **Nada de datos reales** en el repositorio: ni credenciales, ni objetivos, ni información de terceros.

## Cómo trabajamos

- Documentación en español claro, con sus limitaciones a la vista.
- Pruebas automáticas antes de publicar.
- Cada proyecto va en su carpeta, con README. Los cambios se preparan en una rama y pasan a `main` con el visto bueno del dueño: `main` publica también la página.
- Lo dirigido al público general, como `una-sola-llave/`, no supone conocimientos técnicos.
