# Runbook de Incidentes — TuluTech S.A.S.

## Clasificación de severidad
- **SEV1**: Servicio caído para todos los clientes. Requiere respuesta inmediata y comunicación al canal #incidentes cada 30 minutos.
- **SEV2**: Degradación parcial del servicio o afectación a un subconjunto de clientes.
- **SEV3**: Bug menor sin impacto directo a clientes, se gestiona en el backlog normal.

## Pasos ante un SEV1
1. La persona que detecta el incidente lo reporta en el canal #incidentes de Slack con la etiqueta `@oncall`.
2. El ingeniero de guardia (oncall) confirma el incidente y abre un ticket en Jira con prioridad "Blocker".
3. Se activa el "war room" (videollamada permanente) hasta resolver el incidente.
4. Una vez resuelto, se agenda un post-mortem sin culpables (blameless) dentro de las siguientes 48 horas.

## Rotación de guardia (oncall)
La rotación de oncall es semanal y se gestiona en PagerDuty. El calendario se publica cada trimestre.

## Contactos de escalamiento
Si el oncall no responde en 15 minutos, se escala automáticamente al líder técnico del equipo vía PagerDuty.
