# EMI Monitor

Mede quanto o sinal do Wi-Fi oscila e avisa quando a oscilação passa de um limite.

A ideia por trás: motores, geradores e fontes elétricas com defeito emitem ruído eletromagnético, e esse ruído pode aparecer como instabilidade no sinal de rádio. É um experimento com um sensor que todo notebook já tem, não um instrumento de medição. Veja as [limitações](#limitações).

## Como funciona

1. Lê a força do sinal Wi-Fi (RSSI), com `netsh` no Windows e com `iwconfig` ou `/proc/net/wireless` no Linux.
2. Guarda as últimas 10 leituras.
3. Calcula o desvio padrão dessas leituras.
4. Compara o resultado com o limiar, que é 5 dB por padrão.

$$\sigma = \sqrt{\frac{\sum_{i=1}^{n}(x_i - \mu)^2}{n}}$$

| Desvio padrão | Estado |
|---|---|
| abaixo do limiar | `ESTÁVEL` |
| de 1 até menos de 1,5 vez o limiar | `MODERADO` |
| a partir de 1,5 vez o limiar | `ALERTA` |

## Como rodar

Python 3.7 ou mais novo, sem biblioteca externa.

```bash
python3 emi_monitor_mvp.py
python3 emi_monitor_mvp.py --threshold 4.5 --interval 0.5
```

| Opção | Padrão | O que muda |
|---|---|---|
| `--threshold` | 5.0 | limiar do desvio padrão, em dB |
| `--interval` | 1.0 | segundos entre as leituras |

`Ctrl+C` encerra e mostra um resumo.

## Exemplo

Saída do programa para uma sequência de teste em que o sinal cai de repente:

```text
[14:32:15] | RSSI:   -60.0 dBm | σ (Std):   0.00 | Status: ESTÁVEL
[14:32:16] | RSSI:   -60.5 dBm | σ (Std):   0.25 | Status: ESTÁVEL
[14:32:17] | RSSI:   -59.5 dBm | σ (Std):   0.41 | Status: ESTÁVEL
[14:32:18] | RSSI:   -72.0 dBm | σ (Std):   5.21 | Status: MODERADO
[14:32:19] | RSSI:   -78.5 dBm | σ (Std):   7.75 | Status: ALERTA
[14:32:20] | RSSI:   -81.0 dBm | σ (Std):   9.00 | Status: ALERTA
```

## Como calibrar

1. Rode com o notebook parado, em um ambiente tranquilo, e anote o desvio padrão típico.
2. Ligue uma carga por perto, como um ventilador ou um micro-ondas, e compare.
3. Aumente `--threshold` se houver alarme falso e diminua se ele não reagir.

## Limitações

- O sinal do Wi-Fi oscila por outros motivos: alguém andando pela sala, o notebook mudando de lugar, o roteador trocando de canal. O alerta diz que o sinal oscilou, não o que causou a oscilação.
- Uma queda única continua pesando no cálculo até sair da janela de 10 leituras.
- No Windows, o `netsh` informa o sinal em porcentagem inteira. A conversão usada é `dBm ≈ porcentagem / 2 − 100`, então cada passo vale 0,5 dB.
- O resumo final considera só as leituras que ainda estão na janela, no máximo 10.
- Este repositório não traz comparação com um medidor de EMI.

## Próximos passos

- Exportar as leituras em CSV ou JSON
- Guardar o histórico em SQLite
- Suporte a macOS

## Licença

MIT. Veja [LICENSE](LICENSE).
