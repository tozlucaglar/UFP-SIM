# Urban Freight Platform Simulator (UFP-SIM)

This repository contains an open and reproducible modelling framework for simulating last-mile parcel delivery operations. The modelling pipeline estimates parcel demand, assigns shipments to delivery companies and delivery methods, consolidates orders into delivery locations, and simulates last-mile vehicle routing on the road network.

The model is implemented mainly through Jupyter notebooks. The main entry point is:

```text
src/0_run_parcel_delivery_pipeline.ipynb
```

Users only need to modify the settings in the configuration section of this notebook, including the simulation run ID, delivery method shares, transport company shares, and routing parameters. Then run the notebook cells from top to bottom. Before running the pipeline, make sure that all input notebooks are in the correct folder, the required input data are available, and the Python environment has all required packages installed. After running the pipeline, the outputs will be saved in the `output` folder.

---

## Repository structure

```text
.
├── README.md
├── requirements.txt
│
├── input/
│   ├── demand_models/
│   ├── establishments/
│   ├── service_locations/
│   └── sysmo/
│
├── src/
│   ├── 0_run_parcel_delivery_pipeline.ipynb
│   ├── 1.0_demand_private.ipynb
│   ├── 1.1_demand_establishment.ipynb
│   ├── 2.0_shipment_formation.ipynb
│   ├── 2.1_shipment_formation.ipynb
│   └── 3_vehicle_routing_delivery.ipynb
│
├── lib/
│   ├── ors/
│   │   ├── ors_server_starter.py
│   │   └── ors-java/
│   │
│   └── vehicle_routing/
│      
└── output/

```

---

## Main pipeline

The pipeline is organised into three main modelling stages.

### 1. Demand generation

The demand generation stage estimates parcel demand from two sources:

```text
src/1.0_demand_private.ipynb
src/1.1_demand_establishment.ipynb
```

The first notebook generates parcel demand from private consumers. The second notebook generates parcel demand from establishments.

Typical outputs include demand files saved in the `output` folder, for example:

```text
output/df_demand_private_<RUN_ID>.parquet
output/df_demand_establishment_<RUN_ID>.parquet
```

where `<RUN_ID>` is the simulation run identifier.

---

### 2. Shipment formation

Shipment formation is handled by:

```text
src/2.0_shipment_formation.ipynb
src/2.1_shipment_formation.ipynb
```

This stage transforms generated orders into shipments. It includes:

* assigning orders to transport companies,
* assigning delivery methods,
* linking orders to depots,
* assigning out-of-home delivery locations,
* consolidating orders by carrier and delivery location.


The shipment formation stage generates outputs such as:

```text
output/df_delivery_<RUN_ID>.parquet
output/df_shipment_<RUN_ID>.parquet
```

---

### 3. Delivery simulation

The final stage simulates last-mile delivery tours using a vehicle routing problem formulation.

The main notebook is:

```text
src/3_vehicle_routing_delivery.ipynb
```

This notebook uses shipment data, road-network, and vehicle-routing parameters to generate delivery tours.

The delivery simulation outputs are saved in the `output` folder.

---


## Installation
Open your Git Bash and clone the repository:

### 1. Clone the repository

```bash
git clone https://github.com/tozlucaglar/UFP-SIM.git
cd UFP-SIM.git
```

### 2. Create a Python environment

Using `venv`:

```bash
python -m venv .venv
```

Activate the environment.

On Windows:

```bash
.venv\Scripts\activate
```

On macOS/Linux:

```bash
source .venv/bin/activate
```

### 3. Install required packages

```bash
pip install -r requirements.txt
```

---

## Required input data

The pipeline expects input data to be placed in the `input` folder.

### `input/sysmo/`

This folder should contain synthetic population. For sweden, the population could be obtained from the [SySMo](https://data.mendeley.com/datasets/9n29p7rmn5/2) database.


### `input/establishments/`

This folder should contain synthetic establishment data used for establishment-level parcel demand generation.

For Gothenburg municipality, the synthetic establishment data could be obtained from the [SynEst](https://zenodo.org/records/20444332) database.

### `input/service_locations/`

This folder should contain service point and parcel locker location data.

For example, the shipment formation notebook may use files such as:

```text
GB_service_points.csv
```

This file should include the coordinates and transport company information for service points or delivery locations.


### `input/demand_models/`

This folder already contains the calibrated demand models. It could be used as-is, or modified to include additional demand models.


---

## OpenRouteService (ORS) setup
The detailed explanation of the ORS setup can be found in the [ORS documentation](https://giscience.github.io/openrouteservice/run-instance/running-jar).
The Java/Python setup uses a local ORS `.jar` file.

### Steps

1. Download the ORS `.jar` file.
2. Place the file in:

```text
lib/ors/ors-java/
```

3. Download the Sweden OpenStreetMap extract from Geofabrik in `.osm.pbf` format.
4. Place the file in:

```text
lib/ors/ors-java/files/
```

5. Once for the setup, start the ORS server by running:

```bash
ors_server_starter.py
```

The first run may take some time to setup the network. The terminal output will indicate when the ORS instance is running and ready to receive requests.

6. the ORS configuration could be changed in:

```text
lib/ors/ors-java/ors-config.yml
```


---

## Citation

If you use this repository in academic work, please cite the associated paper: 
**Modelling Last-Mile Parcel Deliveries: An Open and Reproducible Framework**
---

## Contact

For questions, please contact:
caglar.tozluoglu@chalmers.se
