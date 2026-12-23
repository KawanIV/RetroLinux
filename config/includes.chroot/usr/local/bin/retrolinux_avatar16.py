"""Schema and native pixel renderer for the RetroLinux 16-bit avatars."""
FIELDS = [('Corpo', 'Apresentação', ['Masculino', 'Feminino', 'Neutro']), ('Corpo', 'Tipo físico', ['Padrão', 'Robusto', 'Esguio']), ('Corpo', 'Altura', ['Média', 'Baixa', 'Alta']), ('Corpo', 'Tom de pele', ['Clara', 'Rosada', 'Dourada', 'Morena', 'Marrom', 'Escura']), ('Cabeça e rosto', 'Formato do rosto', ['Oval', 'Redondo', 'Quadrado', 'Triangular']), ('Cabeça e rosto', 'Formato dos olhos', ['Clássico', 'Redondo', 'Amendoado', 'Pequeno']), ('Cabeça e rosto', 'Cor dos olhos', ['Castanho', 'Azul', 'Verde', 'Cinza', 'Mel', 'Preto']), ('Cabeça e rosto', 'Sobrancelhas', ['Retas', 'Arqueadas', 'Inclinadas']), ('Cabeça e rosto', 'Espessura', ['Normal', 'Fina', 'Grossa']), ('Cabeça e rosto', 'Nariz', ['Pequeno', 'Reto', 'Largo', 'Arrebitado']), ('Cabeça e rosto', 'Boca', ['Fina', 'Lábios', 'Larga', 'Pequena']), ('Cabeça e rosto', 'Expressão', ['Neutra', 'Sorriso', 'Séria', 'Surpresa']), ('Cabelo', 'Estilo', ['Curto', 'Franja', 'Longo', 'Cacheado', 'Rabo de cavalo', 'Moicano', 'Careca', 'Tranças']), ('Cabelo', 'Cor', ['Castanho', 'Preto', 'Ruivo', 'Loiro', 'Grisalho', 'Azul', 'Rosa', 'Verde']), ('Cabelo', 'Volume', ['Normal', 'Baixo', 'Alto']), ('Roupa superior', 'Tipo', ['Camiseta', 'Jaqueta', 'Moletom', 'Túnica', 'Armadura', 'Colete']), ('Roupa superior', 'Cor', ['Verde', 'Azul', 'Vermelho', 'Roxo', 'Laranja', 'Cinza', 'Branco', 'Preto']), ('Roupa superior', 'Estampa', ['Lisa', 'Estrela', 'Pixel', 'Raio', 'Espada', 'Espaço']), ('Roupa inferior', 'Tipo', ['Calça', 'Shorts', 'Saia', 'Cargo']), ('Roupa inferior', 'Cor', ['Azul', 'Preto', 'Verde', 'Vermelho', 'Marrom', 'Cinza', 'Branco', 'Roxo']), ('Calçado', 'Tipo', ['Tênis', 'Botas', 'Descalço', 'Sandálias']), ('Calçado', 'Cor', ['Branco', 'Preto', 'Marrom', 'Azul', 'Vermelho', 'Verde']), ('Adereços', 'Chapéu', ['Nenhum', 'Boné', 'Gorro', 'Chapéu', 'Capacete']), ('Adereços', 'Óculos', ['Nenhum', 'Quadrados', 'Redondos', 'Escuros']), ('Adereços', 'Máscara', ['Nenhuma', 'Faixa', 'Máscara ninja', 'Máscara facial']), ('Adereços', 'Item de mão', ['Nenhum', 'Espada de luz', 'Skate', 'Controle', 'Cajado']), ('Adereços', 'Companheiro', ['Nenhum', 'Gato', 'Cachorro', 'Robozinho']), ('Adereços', 'Veículo', ['Nenhum', 'Skate voador', 'Pequeno kart']), ('Fundo', 'Tipo', ['Transparente', 'Cor sólida', 'Floresta', 'Montanhas', 'Cidade', 'Espaço']), ('Fundo', 'Cor', ['Verde claro', 'Azul claro', 'Lavanda', 'Areia', 'Cinza', 'Preto']), ('Extras', 'Favorito', ['Não', 'Sim'])]
COUNTS=tuple(len(row[2]) for row in FIELDS)

from functools import lru_cache
from pathlib import Path
import os
import shutil
import subprocess
import retrolinux_profiles as profiles

SIZE=64
def sanitized(a):
    v=[0]*len(COUNTS)
    for i,n in enumerate(a[:len(v)]):
        try:v[i]=max(0,min(COUNTS[i]-1,int(n)))
        except (ValueError,TypeError):pass
    return v
def migrate(old):
    a=[0]*12
    for i,n in enumerate(old[:12]):
        try:a[i]=max(0,int(n))
        except (ValueError,TypeError):break
    v=[0]*len(COUNTS)
    v[0]=a[0];v[1]=0 if a[11]==0 else 2 if a[11]==1 else 1
    v[3]=a[2];v[4]=a[1]%4;v[5]=a[4]%4;v[9]=a[5]%4;v[10]=a[6]%4
    v[12]=6 if a[3]==7 else 2 if a[0]==1 else a[3]%6
    v[13]=a[3];v[16]=a[10];v[23]=a[8];v[22]=1 if a[9] else 0
    return sanitized(v)

def values(pid=None):
    folder=profiles.profile(pid)
    if (folder/"avatar-v3").is_file():return sanitized(profiles.read(folder/"avatar-v3").split())
    if (folder/"avatar-v2").is_file():return migrate(profiles.read(folder/"avatar-v2").split())
    return [0]*len(COUNTS)

@lru_cache(maxsize=24)
def bgra_cached(a,exe):
    if exe:
        try:
            p=subprocess.run([exe,"--avatar-bgra",*map(str,a)],capture_output=True,check=True,timeout=3)
            if len(p.stdout)==SIZE*SIZE*4:return p.stdout
        except (OSError,subprocess.SubprocessError):pass
    # Emergency/development fallback only, for a missing native executable.
    import retrolinux_avatar as old
    rgb=old.rgb([a[3],a[13]%6,a[12]%6,a[16]%6,a[23]])
    raw=bytearray(SIZE*SIZE*4)
    for y in range(48):
        for x in range(48):
            n=(y*48+x)*3;dst=((y+8)*SIZE+x+8)*4
            raw[dst:dst+4]=bytes((rgb[n+2],rgb[n+1],rgb[n],255))
    return bytes(raw)

def bgra(a):
    exe=os.getenv("RETROLINUX_AVATAR_RENDERER") or shutil.which("retrolinux-menu")
    return bgra_cached(tuple(sanitized(a)),exe)
