import pandas as pd
import io
from flask import Flask, render_template, request, jsonify, send_file
from modulos_bdt import Veiculo, Viagem, AuditoriaGeral

app = Flask(__name__)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/processar_bdt', methods=['POST'])
def processar_bdt():
    payload = request.json
    dados_bdt = payload.get('viagens', [])
    dados_veiculo = payload.get('veiculo', {})
    
    lista_viagens = []
    relatorios_diarios = {}
    distancia_total_geral = 0

    for d in dados_bdt:
        if not d.get('km_ini') or not d.get('km_fim'):
            continue
        
        v = Viagem(d['dia'], d['h_ini'], d['km_ini'], d['origem'], d['destino'], d['h_fim'], d['km_fim'], d['km_maps'])
        lista_viagens.append(v)
        
        dist_v = v.calcular_distancia()
        tempo_v = v.calcular_tempo()
        distancia_total_geral += dist_v
        
        # Agrupa por dia
        if v.dia not in relatorios_diarios:
            relatorios_diarios[v.dia] = {"distancia_total_dia": 0, "detalhes": []}
            
        relatorios_diarios[v.dia]["distancia_total_dia"] += dist_v
        relatorios_diarios[v.dia]["detalhes"].append({
            "origem": v.origem,
            "destino": v.destino,
            "distancia": dist_v,
            "tempo": f"{tempo_v['horas']}h {tempo_v['minutos']}m",
            "auditoria": v.auditar_local()
        })

    # Auditoria geral de KM recebe todas as viagens cronologicamente
    alertas_gerais = AuditoriaGeral.verificar_continuidade(lista_viagens)

    auditoria_combustivel = None
    if dados_veiculo.get('litros') and float(dados_veiculo['litros']) > 0:
        carro = Veiculo(dados_veiculo['placa'], dados_veiculo['consumo_medio'])
        auditoria_combustivel = AuditoriaGeral.auditar_combustivel_total(
            distancia_total_geral,
            float(dados_veiculo['litros']),
            carro
        )



    return jsonify({
        "resumo_geral": {
            "distancia_total_geral": distancia_total_geral,
            "alertas": alertas_gerais
        },
        "relatorios_diarios": relatorios_diarios,
        "auditoria_combustivel": auditoria_combustivel
    })

@app.route('/api/exportar_excel', methods=['POST'])
def exportar_excel():
    payload = request.json
    dados_bdt = payload.get('viagens', [])
    dados_veiculo = payload.get('veiculo', {})
    
    # Re-processa para obter os resultados da auditoria
    lista_viagens_obj = []
    lista_para_excel = []
    distancia_total = 0

    for d in dados_bdt:
        if not d.get('km_ini') or not d.get('km_fim'): continue
        v = Viagem(d['dia'], d['h_ini'], d['km_ini'], d['origem'], d['destino'], d['h_fim'], d['km_fim'], d['km_maps'])
        dist = v.calcular_distancia()
        tempo = v.calcular_tempo()
        audit = v.auditar_local()
        distancia_total += dist
        lista_viagens_obj.append(v)
        
        lista_para_excel.append({
            "Data": d['dia'],
            "Hora Início": v.h_ini,
            "KM Início": v.km_ini,
            "Origem": v.origem,
            "Destino": v.destino,
            "Hora Fim": v.h_fim,
            "KM Fim": v.km_fim,
            "Distância (KM)": dist,
            "Tempo Gasto": f"{tempo['horas']}h{tempo['minutos']}m",
            "Status Auditoria": audit['status'],
            "Mensagem Auditoria": audit['msg']
        })

    # Auditoria Geral
    aud_cont = AuditoriaGeral.verificar_continuidade(lista_viagens_obj)
    
    resumo_data = {
        "Placa": [dados_veiculo.get('placa')],
        "KM Total": [distancia_total],
        "Status Continuidade": [aud_cont['status']],
        "Alertas": [", ".join(aud_cont['mensagens'])]
    }

    # Criando o Excel em memória
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        pd.DataFrame(lista_para_excel).to_excel(writer, sheet_name='Detalhamento Viagens', index=False)
        pd.DataFrame(resumo_data).to_excel(writer, sheet_name='Resumo Geral', index=False)
    
    output.seek(0)
    
    return send_file(
        output,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name=f"Auditoria_BDT_{dados_veiculo.get('placa')}.xlsx"
    )

if __name__ == '__main__':
    app.run(debug=True)