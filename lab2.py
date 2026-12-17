"""Lab 2 - Providing data to the graphics pipeline.

DEL 1. TRIANGLE – skicka vertexpositioner till OpenGL (bok 2.3)

  1. Definiera datan
  2. Beskriv och ge datan till OpenGL
  3. Skapa shaderprogrammet
  4. Deklarera indata till vertex shadern
  5. Koppla datan till vertex shaderns indata
  6. Rendera

DEL 2. UNIFORM – skicka en konstant (uniform) till shadern (bok 2.4)

  1. Fortsätt från del 1
  2. Lägg till en uniform i vertex shadern
  3. Ge uniformen ett värde

DEL 3. COLOR – ytterligare vertexdata: en färg per vertex (bok 2.3.4)

  1. Fortsätt från del 2
  2. Deklarera indata "in vec3 vertexColor" i vertex shadern
  3. Lägg till färgdatan och gör den tillgänglig för shadern (samma mönster som del 1)
  4. Skicka färgen vidare från vertex shadern till fragment shadern

DEL 4. UNIFORM VECTOR – offset-uniformen blir en vec3 (bok 2.4)

  1. Fortsätt från del 3
  2. Ändra typen på uniformen "offset" till vec3 i vertex shadern
  3. Lägg till offset som en vektoroperation på hela position, inte bara på x
  4. Ge uniformen en 3D-offset från Python i stället för ett enda värde

Kör med (venv aktiverad):   python lab2.py      ESC avslutar.
"""

import numpy
import pygame
from OpenGL.GL import *

# ---------------------------------------------------------------------------
# Fönster + OpenGL-kontext (samma som i lab 1)
# ---------------------------------------------------------------------------
pygame.init()

# Be om OpenGL 3.3 core profile, som matchar "#version 330" i shaders nedan.
pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MAJOR_VERSION, 3)
pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MINOR_VERSION, 3)
pygame.display.gl_set_attribute(pygame.GL_CONTEXT_PROFILE_MASK,
                                pygame.GL_CONTEXT_PROFILE_CORE)

screen_size = (512, 512)
pygame.display.set_mode(screen_size, pygame.DOUBLEBUF | pygame.OPENGL)
pygame.display.set_caption("Lab 2")


# ---------------------------------------------------------------------------
# Steg 1. Definiera datan
# ---------------------------------------------------------------------------
# Tre hörn (vertices) i en triangel, med x, y och z för varje hörn.
# Koordinaterna ligger i "clip space": mitten är (0, 0) och kanterna är -1 och 1.
# Listan är platt (x0, y0, z0, x1, y1, z1, ...). OpenGL ser bara en lång rad
# med tal. Först i steg 5 berättar vi att varje vertex består av 3 tal.
positions = [-0.5, -0.5, 0.0,   # hörn 0: nere till vänster
             0.5, -0.5, 0.0,   # hörn 1: nere till höger
             0.0,  0.5, 0.0]   # hörn 2: uppe i mitten
vertex_count = len(positions) // 3   # 9 tal / 3 komponenter = 3 vertices

# DEL 3, steg 3: Färgdata (från instruktionerna), en RGB-färg per vertex.
# Färg nr N hör ihop med hörn nr N i positions: hörn 0 blir rött, hörn 1
# grönt och hörn 2 blått. Därför måste listorna innehålla lika många vertices.
colors = [1.0, 0.0, 0.0,   # hörn 0: röd
          0.0, 1.0, 0.0,   # hörn 1: grön
          0.0, 0.0, 1.0]   # hörn 2: blå


# ---------------------------------------------------------------------------
# Steg 2. Beskriv och ge datan till OpenGL
# ---------------------------------------------------------------------------
# a) Ett VAO (Vertex Array Object) MINNS hur buffertar är kopplade till
#    shaderns indata, alltså allt som ställs in i steg 5. Det måste vara
#    bundet INNAN kopplingarna görs. I core profile blir det annars ett fel.
vao = glGenVertexArrays(1)
glBindVertexArray(vao)

# b) Lägg datan i en vertexbuffert (VBO) i GPU:ns minne.
#    OpenGL vill ha en sammanhängande array med 32-bitars flyttal. En
#    Python-lista består av Python-objekt, så den konverteras med numpy.
position_array = numpy.array(positions, dtype=numpy.float32)
position_buffer = glGenBuffers(1)                  # be om ett buffert-ID
# nästa anrop gäller den här bufferten
glBindBuffer(GL_ARRAY_BUFFER, position_buffer)
# Kopiera datan till GPU:n. STATIC_DRAW: vi laddar upp en gång och ritar ofta.
glBufferData(GL_ARRAY_BUFFER, position_array, GL_STATIC_DRAW)

# DEL 3, steg 3: Samma sak för färgerna, i en EGEN buffert.
# Varje attribut får alltså sin egen VBO.
color_array = numpy.array(colors, dtype=numpy.float32)
color_buffer = glGenBuffers(1)
glBindBuffer(GL_ARRAY_BUFFER, color_buffer)
glBufferData(GL_ARRAY_BUFFER, color_array, GL_STATIC_DRAW)


# ---------------------------------------------------------------------------
# Steg 3 + 4. Skapa shaderprogrammet och deklarera vertex shaderns indata
# ---------------------------------------------------------------------------
# Vertex shadern körs en gång per vertex.
# Steg 4: "in vec3 position" är vertex shaderns INDATA, ett så kallat attribut.
#   Varje körning av shadern får nästa vertex ur bufferten, 3 tal i taget
#   eftersom typen är vec3. Det fjärde talet (w = 1.0) läggs till här.
#
# DEL 2, steg 2: "uniform float offset" är en UNIFORM.
#   Skillnad mot ett attribut:
#     - attribut ("in"): ett NYTT värde för varje vertex, läses ur en buffert.
#     - uniform:         SAMMA värde för alla vertices i ett ritanrop, och
#                        sätts direkt från Python med glUniform* (steg 3 nedan).
#   Här adderas offset bara till x-koordinaten, så hela triangeln flyttas
#   i sidled. y och z lämnas som de är.
#
# DEL 4, steg 2 + 3: offset är nu en vec3 i stället för en float.
#   Förut (del 2):  uniform float offset;
#                   gl_Position = vec4(position.x + offset, position.y, position.z, 1.0);
#   Nu:             uniform vec3 offset;
#                   gl_Position = vec4(position + offset, 1.0);
#   "position + offset" är en VEKTOROPERATION. GLSL adderar två vec3
#   komponent för komponent: (x + offset.x, y + offset.y, z + offset.z).
#   Det blir kortare kod, och triangeln kan flyttas åt alla håll, inte bara
#   i sidled. GPU:n är byggd för vektorräkning, så det är också naturligt där.
#
# DEL 3, steg 2: "in vec3 vertexColor" är ett ANDRA attribut. Precis som
#   position får varje vertex sitt eget värde ur en buffert (color_buffer).
# DEL 3, steg 4: "out vec3 color" är vertex shaderns UTDATA. Vertex shadern
#   kopierar bara vertexColor dit, så att färgen skickas vidare i pipelinen
#   till fragment shadern.
vertex_shader_code = """
#version 330

in vec3 position;
in vec3 vertexColor;
uniform vec3 offset;
out vec3 color;

void main()
{
    gl_Position = vec4(position + offset, 1.0);
    color = vertexColor;
}
"""

# Fragment shadern körs en gång per pixel (fragment) inuti triangeln.
# DEL 3, steg 4: Den fasta gula färgen (vec4(1.0, 1.0, 0.0, 1.0)) är ersatt
#   med "color" som kommer från vertex shadern.
#   - "in vec3 color" måste ha EXAKT samma namn och typ som "out vec3 color"
#     i vertex shadern. Det kontrolleras när programmet länkas.
#   - Vertex shadern körs bara för 3 hörn, men fragment shadern körs för
#     varje pixel. Under rasteriseringen INTERPOLERAS färgen mellan hörnen.
#     En pixel mitt i triangeln får en blandning av rött, grönt och blått,
#     och därför blir det mjuka färgövergångar.
#   - vec4(color, 1.0): RGB från color, och alfa (genomskinlighet) = 1.0.
fragment_shader_code = """
#version 330

in vec3 color;
out vec4 fragColor;

void main()
{
    fragColor = vec4(color, 1.0);
}
"""


def compile_shader(source, shader_type):
    """Skapa och kompilera en shader. Kastar ett fel med GLSL-loggen om något går fel."""
    shader = glCreateShader(shader_type)
    glShaderSource(shader, source)
    glCompileShader(shader)
    if not glGetShaderiv(shader, GL_COMPILE_STATUS):
        message = glGetShaderInfoLog(shader).decode()
        glDeleteShader(shader)
        raise RuntimeError("Shader compile error:\n" + message)
    return shader


def create_program(vertex_code, fragment_code):
    """Kompilera båda shaders och länka ihop dem till ett program."""
    vertex_shader = compile_shader(vertex_code, GL_VERTEX_SHADER)
    fragment_shader = compile_shader(fragment_code, GL_FRAGMENT_SHADER)

    program = glCreateProgram()
    glAttachShader(program, vertex_shader)
    glAttachShader(program, fragment_shader)
    glLinkProgram(program)
    if not glGetProgramiv(program, GL_LINK_STATUS):
        message = glGetProgramInfoLog(program).decode()
        glDeleteProgram(program)
        raise RuntimeError("Program link error:\n" + message)

    # Shaderobjekten behövs inte när programmet väl är länkat.
    glDeleteShader(vertex_shader)
    glDeleteShader(fragment_shader)
    return program


program = create_program(vertex_shader_code, fragment_shader_code)
glUseProgram(program)   # ritanrop använder det program som är aktivt


# ---------------------------------------------------------------------------
# Steg 5. Koppla datan till vertex shaderns indata
# ---------------------------------------------------------------------------
# a) Var ligger "position" i programmet? -1 betyder att namnet inte finns
#    (felstavat, eller borttaget av kompilatorn för att det inte används).
position_location = glGetAttribLocation(program, "position")
if position_location == -1:
    raise RuntimeError("Attributet 'position' hittades inte i shadern")

# b) glVertexAttribPointer läser från den buffert som är bunden till
#    GL_ARRAY_BUFFER JUST NU, så rätt buffert binds först.
glBindBuffer(GL_ARRAY_BUFFER, position_buffer)

# c) Säg hur bufferten ska läsas:
#      3         -> 3 tal per vertex (vec3)
#      GL_FLOAT  -> varje tal är en 32-bitars float
#      False     -> normalisera inte
#      0, None   -> stride 0 och offset 0: datan ligger tätt packad från början
#    Kopplingen sparas i VAO:t från steg 2.
glVertexAttribPointer(position_location, 3, GL_FLOAT, False, 0, None)

# d) Attribut är avstängda från början. Utan detta anrop läser shadern inte bufferten.
glEnableVertexAttribArray(position_location)

# DEL 3, steg 3: Koppla färgbufferten till "vertexColor" på samma sätt
# (a: hitta platsen, b: bind bufferten, c: beskriv datan, d: slå på).
color_location = glGetAttribLocation(program, "vertexColor")
if color_location == -1:
    raise RuntimeError("Attributet 'vertexColor' hittades inte i shadern")
# Viktigt: bind color_buffer här. Annars kopplas vertexColor till den buffert
# som råkar vara bunden just nu, och då läses färgerna från fel ställe.
glBindBuffer(GL_ARRAY_BUFFER, color_buffer)
glVertexAttribPointer(color_location, 3, GL_FLOAT,
                      False, 0, None)   # 3 tal (r, g, b)
glEnableVertexAttribArray(color_location)


# ---------------------------------------------------------------------------
# DEL 2, steg 3. Ge uniformen ett värde
# ---------------------------------------------------------------------------
# a) Var ligger "offset" i programmet? Den motsvarar glGetAttribLocation, men
#    gäller uniforms. -1 betyder att namnet inte finns (eller inte används).
offset_location = glGetUniformLocation(program, "offset")
if offset_location == -1:
    raise RuntimeError("Uniformen 'offset' hittades inte i shadern")

# b) Sätt värdet.
#    glUniform* gäller det program som är aktivt (glUseProgram i steg 3),
#    så programmet måste vara aktiverat först.
#    Suffixet i funktionsnamnet måste matcha typen i shadern. Annars ger
#    OpenGL felet GL_INVALID_OPERATION:
#      "uniform float" -> glUniform1f(location, x)          (del 2)
#      "uniform vec3"  -> glUniform3f(location, x, y, z)    (del 4)
#
# DEL 4, steg 4: offset är nu tre tal (x, y, z) i stället för ett.
#   Förut (del 2):  offset = 0.5
#                   glUniform1f(offset_location, offset)
#   x = 0.5  -> 0.5 enheter åt höger (hela fönstret är 2 enheter brett, -1..1)
#   y = 0.2  -> 0.2 enheter uppåt
#   z = 0.0  -> ingen förändring i djupled (det syns ändå inte i 2D)
offset = [0.5, 0.2, 0.0]
# *offset packar upp listan till tre argument: glUniform3f(loc, 0.5, 0.2, 0.0)
glUniform3f(offset_location, *offset)


# ---------------------------------------------------------------------------
# Steg 6. Rendera
# ---------------------------------------------------------------------------
glClearColor(0.1, 0.1, 0.1, 1.0)   # mörkgrå bakgrund

clock = pygame.time.Clock()
running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            running = False

    glClear(GL_COLOR_BUFFER_BIT)
    # Rita 3 vertices från index 0 som en triangel. Eftersom VAO:t är bundet
    # vet OpenGL att "position" ska läsas från position_buffer och
    # "vertexColor" från color_buffer (del 3).
    glDrawArrays(GL_TRIANGLES, 0, vertex_count)
    pygame.display.flip()   # visa bilden som just ritats (dubbelbuffring)

    clock.tick(60)          # högst 60 bilder per sekund

pygame.quit()
