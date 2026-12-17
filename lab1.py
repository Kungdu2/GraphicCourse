"""Lab 1 - Setting the stage.

Steg 2: Skapa ett fönster med pygame (med en OpenGL-kontext).
Steg 3: Rendera med OpenGL (shaders, program, VAO, glDrawArrays).
Bok 2.3.2-2.3.4: Vertexdata skickas till GPU:n via attribut (vertexbuffertar)
                 i stället för att hårdkodas i shadern.
"""

import numpy
import pygame
from OpenGL.GL import *

# ---------------------------------------------------------------------------
# Steg 2: Skapa ett fönster med pygame
# ---------------------------------------------------------------------------
pygame.init()

# Be om en OpenGL 3.3 "core profile"-kontext (samma GLSL-version som shaders nedan).
pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MAJOR_VERSION, 3)
pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MINOR_VERSION, 3)
pygame.display.gl_set_attribute(pygame.GL_CONTEXT_PROFILE_MASK,
                                pygame.GL_CONTEXT_PROFILE_CORE)

# OPENGL-flaggan gör att pygame skapar en OpenGL-kontext kopplad till fönstret.
# DOUBLEBUF ger dubbelbuffring: vi ritar i en buffert och visar den med flip().
screen_size = (512, 512)
pygame.display.set_mode(screen_size, pygame.DOUBLEBUF | pygame.OPENGL)
pygame.display.set_caption("Lab 1")

print("OpenGL version:", glGetString(GL_VERSION).decode())
print("Renderer:      ", glGetString(GL_RENDERER).decode())

# ---------------------------------------------------------------------------
# Steg 3: Rendera en punkt med OpenGL
# ---------------------------------------------------------------------------

# Vertex shader: körs en gång per vertex och bestämmer dess position.
# Koordinaterna är i "clip space": (0, 0) är mitten, x och y går från -1 till 1.
#
# "in"-variabler i en vertex shader är ATTRIBUT: varje gång shadern körs får
# den NÄSTA element ur en vertexbuffert. Vertex nr N får position[N] och
# vertexColor[N] – därför måste alla attributlistor vara lika långa.
#
# "out"-variabeln color skickas vidare till fragment shadern. Under
# rasteriseringen interpoleras den mellan hörnen (därav färgövergångarna).
vertex_shader_code = """
#version 330
in vec3 position;
in vec3 vertexColor;
out vec3 color;
void main()
{
    gl_Position = vec4(position, 1.0);
    color = vertexColor;
}
"""

# Fragment shader: körs en gång per pixel (fragment) och bestämmer dess färg.
# Färgen är RGBA, varje komponent mellan 0.0 och 1.0.
# "in vec3 color" måste heta exakt som "out"-variabeln i vertex shadern –
# det kontrolleras när programmet länkas.
fragment_shader_code = """
#version 330
in vec3 color;
out vec4 fragColor;
void main()
{
    fragColor = vec4(color, 1.0);
}
"""


# ---------------------------------------------------------------------------
# Bok 2.3.2: En Attribute-klass
# ---------------------------------------------------------------------------
class Attribute:
    """Håller data för ETT vertexattribut (t.ex. positioner) och dess GPU-buffert.

    Två uppgifter:
      1. upload_data()       – kopiera Python-listan till en vertexbuffert (VBO) på GPU:n.
      2. associate_variable() – koppla bufferten till en "in"-variabel i ett shaderprogram.
    """

    # Antal komponenter per vertex för varje datatyp (size-parametern
    # i glVertexAttribPointer). Alla är flyttal (GL_FLOAT).
    COMPONENTS = {"float": 1, "vec2": 2, "vec3": 3, "vec4": 4}

    def __init__(self, data_type, data):
        if data_type not in Attribute.COMPONENTS:
            raise ValueError("Okänd attributtyp: " + data_type)
        self.data_type = data_type   # "float" | "vec2" | "vec3" | "vec4"
        self.data = data             # t.ex. [[x, y, z], [x, y, z], ...]
        # Be GPU:n om en ledig buffertreferens (bufferten skapas vid första bind).
        self.buffer_ref = glGenBuffers(1)
        self.upload_data()

    def upload_data(self):
        """Skicka self.data till GPU-bufferten.

        Ligger i en egen metod så att man kan ändra self.data senare och
        anropa den igen för att uppdatera bufferten.
        """
        # OpenGL vill ha en platt, sammanhängande array med 32-bitars flyttal.
        # numpy konverterar [[x,y,z], ...] -> float32 och ravel() plattar ut den.
        data = numpy.array(self.data, dtype=numpy.float32)
        # Välj vilken buffert de följande anropen gäller.
        glBindBuffer(GL_ARRAY_BUFFER, self.buffer_ref)
        # Kopiera datan. GL_STATIC_DRAW = vi laddar upp en gång och ritar många gånger.
        glBufferData(GL_ARRAY_BUFFER, data.ravel(), GL_STATIC_DRAW)

    def associate_variable(self, program_ref, variable_name):
        """Koppla bufferten till "in"-variabeln variable_name i programmet.

        Kopplingen sparas i det VAO som är bundet just nu, därför måste
        ett VAO vara bundet innan denna metod anropas.
        """
        # Hitta var variabeln ligger i programmet. -1 betyder att den inte finns
        # (eller att kompilatorn tagit bort den för att den aldrig används).
        variable_ref = glGetAttribLocation(program_ref, variable_name)
        if variable_ref == -1:
            return

        # glVertexAttribPointer läser alltid från bufferten som är bunden
        # till GL_ARRAY_BUFFER, så rätt buffert måste bindas först.
        glBindBuffer(GL_ARRAY_BUFFER, self.buffer_ref)
        # Beskriv hur bufferten ska läsas:
        #   size      = antal komponenter per vertex (vec3 -> 3)
        #   GL_FLOAT  = komponenttyp
        #   False     = normalisera inte
        #   0, None   = stride/offset: datan ligger tätt packad från början
        glVertexAttribPointer(variable_ref, Attribute.COMPONENTS[self.data_type],
                              GL_FLOAT, False, 0, None)
        # Utan detta ignoreras bufferten vid ritning.
        glEnableVertexAttribArray(variable_ref)


def compile_shader(source, shader_type):
    """Skapar och kompilerar en shader. Kastar ett fel om kompileringen misslyckas."""
    shader = glCreateShader(shader_type)
    glShaderSource(shader, source)
    glCompileShader(shader)
    if not glGetShaderiv(shader, GL_COMPILE_STATUS):
        message = glGetShaderInfoLog(shader).decode()
        glDeleteShader(shader)
        raise RuntimeError("Shader compile error:\n" + message)
    return shader


def create_program(vertex_code, fragment_code):
    """Länkar ihop en vertex- och en fragment shader till ett program."""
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

    # Shaderobjekten behövs inte längre när programmet är länkat.
    glDeleteShader(vertex_shader)
    glDeleteShader(fragment_shader)
    return program


# 1-3. Skapa och kompilera shaders, länka och aktivera programmet.
program = create_program(vertex_shader_code, fragment_shader_code)
glUseProgram(program)

# 4. Skapa och binda ett vertex array object (VAO).
#    VAO:t "minns" kopplingarna buffert -> shadervariabel som görs nedan,
#    så det MÅSTE vara bundet innan associate_variable anropas.
vao = glGenVertexArrays(1)
glBindVertexArray(vao)

# 5. Vertexdata (bok 2.3.3-2.3.4): sex hörn i en hexagon, moturs,
#    med en egen färg per hörn. Index N i båda listorna = samma vertex.
position_data = [[0.8,  0.0, 0.0], [0.4,  0.6, 0.0],
                 [-0.4,  0.6, 0.0], [-0.8,  0.0, 0.0],
                 [-0.4, -0.6, 0.0], [0.4, -0.6, 0.0]]
color_data = [[1.0, 0.0, 0.0], [1.0, 0.5, 0.0],
              [1.0, 1.0, 0.0], [0.0, 1.0, 0.0],
              [0.0, 0.0, 1.0], [0.5, 0.0, 1.0]]
vertex_count = len(position_data)

# Attribute skapar en VBO per lista och laddar upp datan...
position_attribute = Attribute("vec3", position_data)
color_attribute = Attribute("vec3", color_data)
# ...och kopplar varje VBO till rätt "in"-variabel i vertex shadern.
position_attribute.associate_variable(program, "position")
color_attribute.associate_variable(program, "vertexColor")

# 6. Sätt punktstorleken (i pixlar) – används om man ritar med GL_POINTS.
glPointSize(10)

# 7. Kör hela pipelinen.
#    Prova att byta GL_TRIANGLE_FAN mot GL_POINTS, GL_LINE_LOOP,
#    GL_LINE_STRIP, GL_LINES eller GL_TRIANGLES (se bok 2.3.3).
glClearColor(1.0, 0.0, 0.0, 0.0)  # första index
glClear(GL_COLOR_BUFFER_BIT)
glDrawArrays(GL_POINTS, 0, vertex_count)
pygame.display.flip()  # Visa det vi ritat.

# ---------------------------------------------------------------------------
# Event-loop: håll fönstret öppet tills användaren stänger det.
# ---------------------------------------------------------------------------
clock = pygame.time.Clock()
running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            running = False
    clock.tick(60)

pygame.quit()
