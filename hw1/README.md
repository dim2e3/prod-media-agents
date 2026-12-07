# Homework 1: GPU Media Worker

Sana 1.6B on a Nebius Serverless Endpoint (preemptible L40S), called from this laptop.
One run: one startup, one model load, 10 images. Costs as in lesson 05: `F/N + c`.

Task: https://github.com/DataTalksClub/production-ai-agents-for-media-generation/blob/main/cohorts/2026/homework/01-consistent-media-generation-on-serverless-gpus/homework.md

## Files

- `prompts.txt`: the 10 prompts (one per line)
- `run_batch.py`: waits for the Endpoint, times startup / load / each image, saves PNGs and `metrics.json`
- `costs.py`: fixed cost per run F, cost per asset c, projection to N = 1000
- `runs/<run-id>/`: the images and `metrics.json` of a run

## Steps

1. Put your 10 prompts in `prompts.txt`.
2. Note the L40S preemptible price for the template preset (`gpu-l40s-a`, `1gpu-8vcpu-32gb`, GPU + vCPU + RAM)
   on https://nebius.com/prices on the day of the run.
3. Open the Sana template: https://console.nebius.com/serverless/endpoint/create?template=sana
   Generate the token and copy it **before** clicking Create.
4. Click **Create**, copy the Endpoint URL, and write `hw1/.env` (see `.env.example`), `chmod 600 hw1/.env`.
5. Right away run:
   ```
   python3 hw1/run_batch.py --region eu-north1
   ```
   If you started it late, pass the creation time from the console: `--created-at 2026-12-06T10:15:30Z`.
6. When it prints `NOW STOP OR DELETE THE ENDPOINT`, stop/delete it in the console.
7. Compute the cost:
   ```
   python3 hw1/costs.py hw1/runs/<run-id>/metrics.json --price-per-hour <USD/h>
   ```
8. Next day: check **Billing → Usage** to confirm that nothing is still billing.

How the times are split: `startup` = Create → first `502 failed to connect to local service`
(container up, model server not listening yet); `load` = that → `/v1/models` returns 200.
Generation times are measured from the laptop, so they include the network.

## Answers

1. Idea: Reference portraits of the 10 characters in the AI Pools promo videos (a website/app that
   renders a pool into a photo of your own yard). The video kit's rule is that AI only makes the
   people and scenes, never the product, and every video needs the same person in every shot, so one
   fixed reference still per character is the first asset to make. I chose it because I'm making
   these videos anyway, and the same cast can go into Homework 3.
2. Model: Sana 1.6B (`Efficient-Large-Model/Sana_1600M_1024px_diffusers`)
3. Modality: Image
4. How: Endpoint
5. GPU: L40S
6. Median generation time per asset, s: 2.16 (run `20261207-203939`, 10 images, 832x1216, 20 steps)
7. Projected cost per asset at N = 1000, USD: 0.000465 (F/N + c with F = $0.0161 per run,
   c = $0.000449 per asset, L40S Intel preemptible at $0.7492/h = GPU + 8 vCPU + 32 GiB RAM,
   eu-north1; storage not included)
