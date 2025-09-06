import random
import string

def gerar_senha_anatel():
    letras_maisculas = string.ascii_lowercase
    letras_minusculas = string.ascii_uppercase
    numeros = string.digits
    simbolos = "!!@#$%&*."  

    senha_parcial = [
        random.choice(letras_maisculas),
        random.choice(letras_minusculas),
        random.choice(numeros),
        random.choice(simbolos),
    ]
    todos_caracteres = letras_maisculas + letras_minusculas + numeros + simbolos
    for _ in range(4):
        senha_parcial.append(random.choice(todos_caracteres))
    return ''.join(senha_parcial)

def gerar_senha(comprimento, usar_letras=True, usar_numeros=True, usar_simbolos=True):
    if comprimento <= 0:
        return "Comprimento inválido!"

    caracteres = ''
    if usar_letras:
        caracteres += string.ascii_letters
    if usar_numeros:
        caracteres += string.digits
    if usar_simbolos:
        caracteres += "!@#$%&*."

    if not caracteres:
        return "Nenhuma opção selecionada!"

    return ''.join(random.choice(caracteres) for _ in range(comprimento))
