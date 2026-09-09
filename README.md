# EMI Monitor — Detecção de Interferência Eletromagnética via RSSI

Monitor de volatilidade de sinal Wi-Fi para inferência de instabilidade elétrica e ruído eletromagnético (EMI) em tempo real.

## Princípio Físico

Redes elétricas instáveis, geradores sob carga e motores emitem ruído eletromagnético de alta frequência que degrada a recepção de ondas de rádio. Este MVP captura flutuações bruscas na força de sinal Wi-Fi (RSSI) e classifica a volatilidade estatística como indicador indireto de EMI.

## Características

- ✅ **Captura nativa do SO**: Windows (`netsh`) + Linux (`iwconfig`)
- ✅ **Janela móvel FIFO**: Últimas 10 leituras RSSI
- ✅ **Métrica em tempo real**: Desvio padrão (σ) dos valores
- ✅ **3 níveis de classificação**: ESTÁVEL / MODERADO / ALERTA
- ✅ **Tratamento robusto de erros**: KeyboardInterrupt, W-Fi down, falhas de permissão
- ✅ **Sem dependências externas**: Apenas stdlib Python
- ✅ **CLI parametrizável**: `--threshold` e `--interval` ajustáveis

## Requisitos

- Python 3.7+
- Windows 10+ ou Linux com `iwconfig` / acesso a `/proc/net/wireless`
- Conexão Wi-Fi ativa

## Instalação

```bash
git clone https://github.com/alexandreohiro/emi-monitor.git
cd emi-monitor
```

## Uso

### Windows
```bash
python emi_monitor_mvp.py --threshold 5.0 --interval 1.0
```

### Linux
```bash
python3 emi_monitor_mvp.py --threshold 4.5 --interval 0.5
```

### Ajustes Comuns

| Flag | Padrão | Descrição |
|---|---|---|
| `--threshold` | 5.0 | Desvio padrão máximo para "ESTÁVEL" (dBm) |
| `--interval` | 1.0 | Intervalo entre leituras (segundos) |

## Saída Típica

```
[INICIO] Monitor EMI iniciado no Windows
[CONFIG] Tamanho de janela: 10 | Limiar σ: 5.0
--------------------------------------------------------------------------------
Horário      | RSSI (dBm)   | Desvio Padrão  | Status
--------------------------------------------------------------------------------
[14:32:15] | RSSI:   -65.0 dBm |   σ:   0.00 | Status: ESTÁVEL
[14:32:16] | RSSI:   -64.8 dBm |   σ:   0.14 | Status: ESTÁVEL
[14:32:17] | RSSI:   -65.2 dBm |   σ:   0.18 | Status: ESTÁVEL
[14:32:18] | RSSI:   -58.0 dBm |   σ:   3.15 | Status: ESTÁVEL
[14:32:19] | RSSI:   -70.5 dBm |   σ:   5.42 | Status: MODERADO
[14:32:20] | RSSI:   -72.1 dBm |   σ:   6.80 | Status: ALERTA
```

## Arquitetura

```python
EMIMonitor
├── capture_rssi_windows()      # Captura via netsh
├── capture_rssi_linux()        # Captura via iwconfig / /proc
├── calculate_std_dev()         # Desvio padrão da janela FIFO
├── classify_status()           # Classificação por limiar
└── run()                       # Loop principal
```

### Fórmula de Volatilidade

$$\sigma = \sqrt{\frac{\sum_{i=1}^{n}(x_i - \mu)^2}{n}}$$

Onde:
- $x_i$ = RSSI da i-ésima leitura (dBm)
- $\mu$ = Média das n leituras
- $n$ = Tamanho da janela (10)

## Conversão RSSI (Windows)

```
dBm ≈ (sinal_porcentagem / 2) − 100
```

Exemplo: 60% → (60/2) − 100 = −70 dBm

## Calibração em Campo

1. **Baseline**: Execute em ambiente com rede estável, anote σ típico
2. **Teste de EMI**: Ligue carga próxima (ventilador, micro-ondas, gerador)
3. **Ajuste**: Se falsos positivos, aumente `--threshold`; se falsos negativos, reduza

## Tratamento de Erros

| Cenário | Comportamento |
|---|---|
| W-Fi desligado | Log [AVISO], retry automático |
| Falha de permissão | Captura exceção, continua |
| SO não suportado | Erro claro + exit 1 |
| Ctrl+C (KeyboardInterrupt) | Graceful shutdown + resumo |

## Casos de Uso

- **Diagnóstico de rede elétrica**: Identificar picos de instabilidade
- **Troubleshooting IoT**: Correlacionar dropout com ruído EMI
- **Monitoramento de gerador**: Detectar intermitência de carga
- **Pesquisa**: Baseline de qualidade RF em ambiente específico

## Roadmap Futuro

- [ ] Export para CSV / JSON
- [ ] Persistência em SQLite
- [ ] Dashboard HTTP simples
- [ ] Alertas via webhook (Discord/Slack)
- [ ] Suporte macOS (airport command)

## Licença

MIT

## Autor

**Alexandre Ohiro** — Software Engineer & Embedded Systems  
GitHub: [@alexandreohiro](https://github.com/alexandreohiro)

---

**Status**: MVP funcional, pronto para produção. Feedback & PRs bem-vindos.
