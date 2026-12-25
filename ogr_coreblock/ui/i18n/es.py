# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spanish of the texts of ``ogr_coreblock.ui`` (rule 2 of AGENTS.md): {English key: Spanish}."""

ES: dict[str, str] = {
    # spec 014: the stereonet; the status text (RF-10)
    "Plane (dip/dip direction): %s/%s": "Plano (buzamiento/dirección de buzamiento): %s/%s",
    "Line (trend/plunge): %s/%s": "Línea (dirección/inmersión): %s/%s",
    # the net (RF-1, RF-21)
    "N": "N",
    "E": "E",
    "S": "S",
    "W": "O",
    "Equal angle": "Igual ángulo",
    "Equal area": "Igual área",
    "Lower hemisphere": "Hemisferio inferior",
    "Upper hemisphere": "Hemisferio superior",
    "Add joints to see them here": "Añade juntas para verlas aquí",
    # the legend (RF-5, RF-6)
    "Planes": "Planos",
    "Name": "Nombre",
    "Colour": "Color",
    "Failures": "Roturas",
    "Dip (°)": "Buzamiento (°)",
    "Dip direction (°)": "Dir. de buzamiento (°)",
    "Joint sets": "Familias",
    "Symbols": "Símbolos",
    "Pole": "Polo",
    "Intersection": "Intersección",
    "Line": "Línea",
    "Failure": "Rotura",
    # output (RF-15)
    "Stereonet": "Estereográfica",
    # the commands (RF-7, RF-18, RF-19)
    "Show planes": "Mostrar planos",
    "Show poles": "Mostrar polos",
    "Show intersections": "Mostrar intersecciones",
    "Show failures": "Mostrar roturas",
    "Show legend": "Mostrar leyenda",
    "No grid": "Sin rejilla",
    "Polar grid": "Rejilla polar",
    "Equatorial grid": "Rejilla ecuatorial",
    "Custom grid": "Rejilla personalizada",
    "Copy to clipboard": "Copiar al portapapeles",
    "Stereonet options...": "Opciones de la estereográfica...",
    "No failures to show: compute the analysis first": "No hay roturas que mostrar: calcula antes el análisis",
    # the fields (RF-12)
    "Dip": "Buzamiento",
    "Dip direction": "Dirección de buzamiento",
    # the options dialog (RF-7, RF-8)
    "Stereonet options": "Opciones de la estereográfica",
    "Visibility": "Visibilidad",
    "Projection": "Proyección",
    "Hemisphere": "Hemisferio",
    "Grid": "Rejilla",
    "Axis trend": "Dirección del eje",
    "Axis plunge": "Inmersión del eje",
    "Only for the custom grid": "Solo para la rejilla personalizada",
    # the symbols of the poles and the intersections (change of 2026-12-25, RF-25)
    "Pole symbol": "Símbolo del polo",
    "Pole size": "Tamaño del polo",
    "Intersection symbol": "Símbolo de la intersección",
    "Intersection size": "Tamaño de la intersección",
    "Automatic": "Automático",
    "Square": "Cuadrado",
    "Triangle": "Triángulo",
    "Circle": "Círculo",
    "Diamond": "Rombo",
    "Cross": "Aspa",
    "Plus sign": "Cruz",
    "Automatic: each intersection keeps its own symbol": "Automático: cada intersección conserva su símbolo",
    # spec 015: the 3D view; the panels (RF-5) and the view cube and axes (RF-4)
    "Plan": "Planta",
    "Perspective": "Perspectiva",
    "Front": "Alzado",
    "Side": "Perfil",
    "Top": "Arriba",
    "Bottom": "Abajo",
    "North": "Norte",
    "South": "Sur",
    "East": "Este",
    "West": "Oeste",
    "Up": "Arriba",
    # the messages (RF-15, RF-18)
    "The 3D view cannot start: this computer gives no OpenGL 3.2 graphics to draw it. Update the graphics driver, or use a computer with 3D graphics; everything else keeps working.":
        "La vista 3D no puede arrancar: este equipo no da gráficos OpenGL 3.2 para dibujarla. Actualiza el "
        "controlador gráfico o usa un equipo con gráficos 3D; todo lo demás sigue funcionando.",
    "No blocks to show": "No hay bloques que mostrar",
    "Blocks not drawn (empty or unbounded): %d": "Bloques sin dibujar (vacíos o no acotados): %d",
    # the commands (RF-19) and the controls (RF-1, RF-8)
    "Perspective view": "Vista en perspectiva",
    "Plan view": "Vista en planta",
    "Front view": "Vista de alzado",
    "Side view": "Vista de perfil",
    "Four views": "Cuatro vistas",
    "Zoom to fit": "Encuadrar",
    "Zoom to fit all": "Encuadrar todo",
    "Previous view": "Vista anterior",
    "Show surroundings": "Mostrar el entorno",
    "Show edges": "Mostrar aristas",
    "Wireframe": "Alámbrico",
    "Show block labels": "Mostrar etiquetas de los bloques",
    "Show bolts": "Mostrar bulones",
    "Show arrows": "Mostrar flechas",
    "Show contours": "Mostrar contornos",
    "Hide block": "Ocultar bloque",
    "Show all blocks": "Mostrar todos los bloques",
    "Reset block translation": "Devolver los bloques a su sitio",
    "Separate blocks": "Separar bloques",
    "Surroundings opacity": "Opacidad del entorno",
    "There are no surroundings in this view": "No hay entorno en esta vista",
    "The surroundings are hidden": "El entorno está oculto",
    "There are no bolts in this view": "No hay bulones en esta vista",
    "There are no arrows in this view": "No hay flechas en esta vista",
    "There are no contours in this view": "No hay contornos en esta vista",
    "There are no blocks in this view": "No hay bloques en esta vista",
    "There is no previous view": "No hay vista anterior",
    # change of 2026-12-25: the wireframe (RF-45)
    "The wireframe has no faces to show the contours on": "El modo alámbrico no tiene caras donde mostrar los contornos",
    "The wireframe always shows the edges": "El modo alámbrico siempre muestra las aristas",
    "In wireframe the lines of the surroundings are opaque: only 0 % hides them":
        "En modo alámbrico las líneas del entorno son opacas: solo el 0 % las oculta",
    "Click a block first": "Haz clic antes en un bloque",
    "No block is hidden": "No hay ningún bloque oculto",
    "The blocks are in their places": "Los bloques están en su sitio",
    "No block has a direction to move in": "Ningún bloque tiene una dirección en la que moverse",
    # change of 2026-12-11: handles (RF-31) and rulers (RF-32, RF-33)
    "Put the blocks back in place to move the ends": "Devuelve los bloques a su sitio para mover los extremos",
    "m": "m",
    # change of 2026-12-11 (2): the name of an axis of the program with the unit, on its ruler (RF-38)
    "%s (%s)": "%s (%s)",
    "Rulers in orthogonal views": "Reglas en las vistas ortogonales",
    "Shown in the plan, front and side views and on the faces of the view cube, while they are not turned":
        "Salen en la planta, el alzado y el perfil y en las caras del cubo, mientras no se giran",
}

# spec 017: the window's side of the automation (RF-53), the title of the dialog of progress
ES["Computing"] = "Calculando"

# spec 016: the common editors, in their own table
from .es_editors import ES_EDITORS  # noqa: E402

ES.update(ES_EDITORS)
