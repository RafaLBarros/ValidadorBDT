from datetime import datetime

class Veiculo:
    def __init__(self, placa, consumo_medio):
        self.placa = placa
        self.consumo_medio = float(consumo_medio)

class Viagem:
    def __init__(self, dia, h_ini, km_ini, origem, destino, h_fim, km_fim, km_esperado_maps=None):
        self.dia = dia
        # Pega apenas HH:MM para evitar problemas se o HTML enviar segundos (HH:MM:SS)
        self.h_ini = h_ini[:5] if h_ini else "00:00"
        self.km_ini = float(km_ini)
        self.origem = origem
        self.destino = destino
        self.h_fim = h_fim[:5] if h_fim else "00:00"
        self.km_fim = float(km_fim)
        self.km_esperado_maps = float(km_esperado_maps) if km_esperado_maps else None

    def calcular_distancia(self):
        return self.km_fim - self.km_ini

    def calcular_tempo(self):
        formato = "%H:%M"
        try:
            t1 = datetime.strptime(self.h_ini, formato)
            t2 = datetime.strptime(self.h_fim, formato)
            delta = t2 - t1
            minutos = delta.total_seconds() / 60
            if minutos < 0: # Trata viagens que viram a meia-noite
                minutos += 24 * 60
            horas = int(minutos // 60)
            mins = int(minutos % 60)
            return {"horas": horas, "minutos": mins}
        except ValueError:
            return {"horas": 0, "minutos": 0}

    def auditar_local(self, margem=0.20):
        distancia_real = self.calcular_distancia()
        if self.km_esperado_maps and distancia_real > self.km_esperado_maps:
            desvio = abs(distancia_real - self.km_esperado_maps)
            if desvio > (self.km_esperado_maps * margem):
                return {"status": "ALERTA", "msg": f"Suspeito: Fez {distancia_real}km (Maps previa {self.km_esperado_maps}km)"}
        return {"status": "OK", "msg": "Consistente"}

class AuditoriaGeral:
    @staticmethod
    def verificar_continuidade(viagens):
        alertas = []
        for i in range(len(viagens) - 1):
            v_atual = viagens[i]
            v_prox = viagens[i+1]
            
            if v_prox.km_ini != v_atual.km_fim:
                diferenca = v_prox.km_ini - v_atual.km_fim
                if v_atual.dia == v_prox.dia:
                    alertas.append(f"Furo no mesmo dia ({v_atual.dia}): {diferenca}km perdidos entre '{v_atual.destino}' e a saída de '{v_prox.origem}'.")
                else:
                    dia_a_fmt = "/".join(v_atual.dia.split("-")[::-1])
                    dia_p_fmt = "/".join(v_prox.dia.split("-")[::-1])
                    alertas.append(f"Furo entre dias: {diferenca}km rodados sem registro entre {dia_a_fmt} e {dia_p_fmt}.")
                    
        # NOVA LÓGICA DE RETORNO COM STATUS
        if alertas:
            return {"status": "ALERTA", "mensagens": alertas}
        return {"status": "OK", "mensagens": ["Continuidade de KM perfeita em todo o período."]}

    @staticmethod
    def auditar_combustivel_total(distancia_total, litros_informados, veiculo, margem=0.15):
        # ... o resto continua igual ...
        consumo_esperado = distancia_total / veiculo.consumo_medio
        limite_superior = consumo_esperado * (1 + margem)
        km_por_litro_real = distancia_total / litros_informados if litros_informados > 0 else 0

        status = "OK"
        msg = f"Consumo na média (Esperado: ~{consumo_esperado:.1f}L)."

        if litros_informados > limite_superior:
            status = "ALERTA"
            msg = f"Esperado: {consumo_esperado:.1f}L | Informado: {litros_informados:.1f}L."

        return {
            "status": status,
            "mensagem": msg,
            "km_por_litro_real": km_por_litro_real
        }