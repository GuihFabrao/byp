from math import ceil

import models


def verificar_compatibilidade(
    componentes: list[models.Componente],
    categoria_em_foco: str | None = None,
) -> dict[str, bool | list[str]]:
    por_categoria = {componente.categoria_id: componente for componente in componentes}
    verificacoes = []
    pendencias = []
    avisos = []
    incompatibilidades = []

    def aplicar_regras(categorias):
        return categoria_em_foco is None or categoria_em_foco in categorias

    processador = por_categoria.get("processador")
    placa_mae = por_categoria.get("placa-mae")
    memoria = por_categoria.get("memoria")
    placa_video = por_categoria.get("placa-video")
    gabinete = por_categoria.get("gabinete")
    fonte = por_categoria.get("fonte")

    if processador and placa_mae and aplicar_regras({"processador", "placa-mae"}):
        if not processador.soquete or not placa_mae.soquete:
            pendencias.append("Informe os soquetes do processador e da placa-mãe.")
        elif processador.soquete.casefold() != placa_mae.soquete.casefold():
            incompatibilidades.append(
                f"O soquete do processador ({processador.soquete}) não corresponde "
                f"ao da placa-mãe ({placa_mae.soquete})."
            )
        else:
            verificacoes.append("Soquete do processador e da placa-mãe compatível.")

    if memoria and placa_mae and aplicar_regras({"memoria", "placa-mae"}):
        if not memoria.tipo_memoria or not placa_mae.tipo_memoria:
            pendencias.append("Informe o tipo de memória da RAM e da placa-mãe.")
        elif memoria.tipo_memoria.casefold() != placa_mae.tipo_memoria.casefold():
            incompatibilidades.append(
                f"A memória {memoria.tipo_memoria} não é compatível com "
                f"a placa-mãe {placa_mae.tipo_memoria}."
            )
        else:
            verificacoes.append("Tipo de memória compatível com a placa-mãe.")

    if placa_mae and gabinete and aplicar_regras({"placa-mae", "gabinete"}):
        formatos = gabinete.formatos_suportados or []
        if not placa_mae.formato or not formatos:
            pendencias.append(
                "Informe o formato da placa-mãe e os formatos suportados pelo gabinete."
            )
        elif placa_mae.formato.casefold() not in {
            formato.casefold() for formato in formatos
        }:
            incompatibilidades.append(
                f"O gabinete não suporta o formato {placa_mae.formato} da placa-mãe."
            )
        else:
            verificacoes.append("Formato da placa-mãe suportado pelo gabinete.")

    if placa_video and gabinete and aplicar_regras({"placa-video", "gabinete"}):
        if not placa_video.comprimento_mm or not gabinete.comprimento_gpu_max_mm:
            pendencias.append(
                "Informe o comprimento da placa de vídeo e o limite do gabinete."
            )
        elif placa_video.comprimento_mm > gabinete.comprimento_gpu_max_mm:
            incompatibilidades.append(
                f"A placa de vídeo ({placa_video.comprimento_mm} mm) excede "
                f"o limite do gabinete ({gabinete.comprimento_gpu_max_mm} mm)."
            )
        else:
            verificacoes.append("Comprimento da placa de vídeo suportado pelo gabinete.")

    if (
        processador
        and placa_video
        and fonte
        and aplicar_regras({"processador", "placa-video", "fonte"})
    ):
        if not processador.consumo_w or not placa_video.consumo_w or not fonte.potencia_w:
            pendencias.append(
                "Informe o consumo do processador e da placa de vídeo, "
                "e a potência da fonte."
            )
        else:
            consumo_combinado = processador.consumo_w + placa_video.consumo_w
            margem_recomendada = ceil(consumo_combinado * 1.25 + 100)
            if fonte.potencia_w < consumo_combinado:
                incompatibilidades.append(
                    f"A fonte ({fonte.potencia_w} W) não cobre o consumo combinado "
                    f"de processador e placa de vídeo ({consumo_combinado} W)."
                )
            elif fonte.potencia_w < margem_recomendada:
                avisos.append(
                    f"A fonte tem {fonte.potencia_w} W; recomenda-se pelo menos "
                    f"{margem_recomendada} W para uma margem de segurança."
                )
            else:
                verificacoes.append("Potência da fonte atende à margem recomendada.")

    return {
        "compativel": not incompatibilidades,
        "verificacoes": verificacoes,
        "pendencias": pendencias,
        "avisos": avisos,
        "incompatibilidades": incompatibilidades,
    }
