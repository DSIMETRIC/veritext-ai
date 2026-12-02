# VeriText AI

Experimental AI agent for contextual text analysis and authorship investigation by Dsimetric. MVP en español, no validado como detector de IA. No requiere claves de APIs externas.

## Inicio

Requiere Docker y Docker Compose v2. Se recomienda 16 GB de RAM o más, según el modelo.

```bash
docker compose up -d --build
docker compose exec ollama ollama pull qwen2.5:7b
```

Abrir http://localhost:8000 (API: /docs). La descarga inicial necesita Internet. La inferencia se realiza localmente, sin búsqueda web. La API solo se publica en loopback. No hay autenticación: no exponer a redes externas. Los documentos no se guardan deliberadamente en una base de datos. No hay garantía de aislamiento de red; configurar firewall si se requiere.

## Arquitectura modular (v0.2.0-dev)

Cinco agentes especializados: planificador, lingüístico, contextual, síntesis y crítico. Herramientas registradas mediante contratos; proveedor LLM sustituible por inyección de dependencias. Ollama es el único adaptador de producción implementado por ahora. Ver [arquitectura](docs/ARCHITECTURE.md).

## Flujo

1. Cálculo de métricas descriptivas.
2. El LLM local selecciona herramientas según contexto y muestras.
3. Agentes lingüístico y contextual concurrentes, seguidos de síntesis estructurada.
4. Agente crítico revisa el borrador (puede usar el mismo modelo).
5. Validación de citas y abstención para textos cortos.

No se generan porcentajes de autoría. Las muestras deben ser comparables en género, idioma y longitud. No usar para decisiones disciplinarias. No es una prueba de autoría y no distingue de forma fiable entre corrección humana y asistencia de IA.

## Pruebas

```bash
pip install -r requirements.txt
python -m unittest discover -s tests
```

## Pendiente

- Validación con corpus etiquetado en español y medición de falsos positivos.
- Clasificador especializado, fuentes externas opcionales, metadatos de documentos.
- Evaluación de resistencia a prompt injection y pruebas de integración con Ollama.
- Autenticación y límites de peticiones antes de desplegar en red.
- Fijar digest de imagen Ollama para despliegues reproducibles.
- Licencia pendiente de aprobación de Dsimetric.

## Repositorio

```bash
git clone https://github.com/DSIMETRIC/veritext-ai.git
cd veritext-ai
```
