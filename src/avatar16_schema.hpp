// Generated from avatar16 schema; original RetroLinux options.
#pragma once
#include <array>
#include <vector>
namespace avatar16 {
struct Field{const char* group;const char* label;std::vector<const char*> options;};
inline const std::array<Field,31> fields={{
{"Corpo","Apresentação",{"Masculino","Feminino","Neutro"}},
{"Corpo","Tipo físico",{"Padrão","Robusto","Esguio"}},
{"Corpo","Altura",{"Média","Baixa","Alta"}},
{"Corpo","Tom de pele",{"Clara","Rosada","Dourada","Morena","Marrom","Escura"}},
{"Cabeça e rosto","Formato do rosto",{"Oval","Redondo","Quadrado","Triangular"}},
{"Cabeça e rosto","Formato dos olhos",{"Clássico","Redondo","Amendoado","Pequeno"}},
{"Cabeça e rosto","Cor dos olhos",{"Castanho","Azul","Verde","Cinza","Mel","Preto"}},
{"Cabeça e rosto","Sobrancelhas",{"Retas","Arqueadas","Inclinadas"}},
{"Cabeça e rosto","Espessura",{"Normal","Fina","Grossa"}},
{"Cabeça e rosto","Nariz",{"Pequeno","Reto","Largo","Arrebitado"}},
{"Cabeça e rosto","Boca",{"Fina","Lábios","Larga","Pequena"}},
{"Cabeça e rosto","Expressão",{"Neutra","Sorriso","Séria","Surpresa"}},
{"Cabelo","Estilo",{"Curto","Franja","Longo","Cacheado","Rabo de cavalo","Moicano","Careca","Tranças"}},
{"Cabelo","Cor",{"Castanho","Preto","Ruivo","Loiro","Grisalho","Azul","Rosa","Verde"}},
{"Cabelo","Volume",{"Normal","Baixo","Alto"}},
{"Roupa superior","Tipo",{"Camiseta","Jaqueta","Moletom","Túnica","Armadura","Colete"}},
{"Roupa superior","Cor",{"Verde","Azul","Vermelho","Roxo","Laranja","Cinza","Branco","Preto"}},
{"Roupa superior","Estampa",{"Lisa","Estrela","Pixel","Raio","Espada","Espaço"}},
{"Roupa inferior","Tipo",{"Calça","Shorts","Saia","Cargo"}},
{"Roupa inferior","Cor",{"Azul","Preto","Verde","Vermelho","Marrom","Cinza","Branco","Roxo"}},
{"Calçado","Tipo",{"Tênis","Botas","Descalço","Sandálias"}},
{"Calçado","Cor",{"Branco","Preto","Marrom","Azul","Vermelho","Verde"}},
{"Adereços","Chapéu",{"Nenhum","Boné","Gorro","Chapéu","Capacete"}},
{"Adereços","Óculos",{"Nenhum","Quadrados","Redondos","Escuros"}},
{"Adereços","Máscara",{"Nenhuma","Faixa","Máscara ninja","Máscara facial"}},
{"Adereços","Item de mão",{"Nenhum","Espada de luz","Skate","Controle","Cajado"}},
{"Adereços","Companheiro",{"Nenhum","Gato","Cachorro","Robozinho"}},
{"Adereços","Veículo",{"Nenhum","Skate voador","Pequeno kart"}},
{"Fundo","Tipo",{"Transparente","Cor sólida","Floresta","Montanhas","Cidade","Espaço"}},
{"Fundo","Cor",{"Verde claro","Azul claro","Lavanda","Areia","Cinza","Preto"}},
{"Extras","Favorito",{"Não","Sim"}}
}};
constexpr int field_count=31;
using Values=std::array<int,field_count>;
}
