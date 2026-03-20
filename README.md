# Network Coverage Platform  
This project includes functionality to enable real estate agencies to get the network coverage 
for homes they are renting out.


# Local Development Setup
## Prerequisites
To run this project locally, you need to have Docker installed and be able to spin up docker containers using `docker compose` commands.

To install docker, or get more information, see '[Get Docker](https://docs.docker.com/get-started/get-docker/)' setup guide.


## Environment Variables
 
Create a local `.env` file in `network_coverage_backend` *(i.e. same level as `src` and `docker-compose.yml`)* and copy the below into in.
 
```
DEBUG=True
DATABASE_URL="postgis://postgres:postgres@db:5432/coverage_db"
SECRET_KEY=django-insecure-9333p#uq!9edn7$$$)oi43*nh!&1njid)ye0h6v8d2xl6eaevn
ALLOWED_HOSTS=localhost,127.0.0.1,0.0.0.0
```
 
## Setup and Run the Network Coverage Backend

### Build the docker image
```bash
docker compose build
```
This may take a few minutes depending on your internet connection.

### Run server
To start the server in the background please run:
```bash
docker compose up -d
```

Following this the backend service will be running at `localhost:8000`.

If you want to run the server in the foreground, just remove the `-d`.
You'll want to do this to see logging.

Now that the service is running, you must perform db migrations and load coverage data from the provided csv.

### Perform database migrations
```bash
docker compose exec backend python manage.py migrate
```
### Load coverage data from csv provided
```bash
docker compose exec backend python manage.py load_coverage
```

### To Run Tests
```bash
docker compose exec backend python manage.py test
```

---
# Calling the 'Operator Coverage' API

The coverage endpoint accepts one or more French addresses and returns mobile
network coverage data for all four French operators (Bouygues, Free, Orange, SFR)
across 2G, 3G, and 4G technologies.

The below will guide you through the endpoint, the request and response bodies, ways to test as well as expected behaviours.

## Endpoint
**Base URL (local):** `http://127.0.0.1:8000` or `http://localhost:8000`

```
POST /api/v1/coverage/
```

## Request Body

Send a JSON body with an `addresses` key containing a list of strings.

```json
{
  "addresses": [
    "1 Bd de Parc, 77700 Coupvray",
    "157 boulevard Mac Donald 75019 Paris",
    "17 Rue René Cassin, 51430 Bezannes"
  ]
}
```


## Response Body

A list of objects — one per address — each containing the original address and a
`coverage` mapping.

```json
[
  {
    "address": "1 Bd de Parc, 77700 Coupvray",
    "coverage": {
      "Bouygues": { "2G": true, "3G": true, "4G": true },
      "Free": { "2G": false, "3G": true, "4G": true },
      "Orange": { "2G": true, "3G": true, "4G": true },
      "SFR": { "2G": true, "3G": true, "4G": true }
    }
  },
  {
    "address": "157 boulevard Mac Donald 75019 Paris",
    "coverage": {
      "Bouygues": { "2G": true, "3G": true, "4G": true },
      "Free": { "2G": false, "3G": true, "4G": true },
      "Orange": { "2G": true, "3G": true, "4G": true },
      "SFR": { "2G": true, "3G": true, "4G": true }
    }
  },
  {
    "address": "17 Rue René Cassin, 51430 Bezannes",
    "coverage": {
      "Bouygues": { "2G": true, "3G": true, "4G": true },
      "Free": { "2G": false, "3G": true, "4G": true },
      "Orange": { "2G": true, "3G": true, "4G": true },
      "SFR": { "2G": true, "3G": true, "4G": true }
    }
  }
]

```

## Example ways to call the endpoint

### Using a curl command

Single address example:

```bash
curl -X POST http://127.0.0.1:8000/api/v1/coverage/ \
  -H "Content-Type: application/json" \
  -d '{"addresses": ["1 Bd de Parc, 77700 Coupvray"]}'
```

Multiple addresses example:

```bash
curl -X POST http://127.0.0.1:8000/api/v1/coverage/ \
  -H "Content-Type: application/json" \
  -d '{
    "addresses": [
      "1 Bd de Parc, 77700 Coupvray",
      "157 boulevard Mac Donald 75019 Paris"
    ]
  }'
```

### Using Python

You will need to have `requests` installed.

```python
import json
import requests

response = requests.post(
    "http://127.0.0.1:8000/api/v1/coverage/",
    json={
        "addresses": [
            "1 Bd de Parc, 77700 Coupvray",
            "157 boulevard Mac Donald 75019 Paris",
            "17 Rue René Cassin, 51430 Bezannes",
        ]
    }
)

response.raise_for_status()
print(json.dumps(response.json(), indent=2))
```

## Standard Error Responses

### Missing `addresses` field

```json
{ "addresses": ["This field is required."] }
```

### Invalid API method

```json
{ "error" : "Only POST method is allowed" }
```

### Issue with downstream service

```json
{
  "error": "The downstream geocoding service is temporarily unavailable. Please try again shortly. If problem persists, contact customer support."
}
```


## Status codes

| Status | Meaning |
|--------|---------|
| `200` | Success — results returned for all addresses (`coverage: {}` per address for no data found) |
| `400` | Missing or invalid request body |
| `405` | Method not allowed |
| `503` | Service Temporarily Unavailable |
| `500` | Internal server error |

## Additional Notes on Expected Behaviour

- **Addresses are preserved in response** — results are returned with the address as the key.
- **Unlikely event of a empty coverage `{}` in response** — either the address could not be geocoded, or no cell
  towers were found within range. This is not an error — it is a valid response.
- **Addresses should be as complete as possible** — include street number, street name,
  postcode, and city for best geocoding results.
- **Coverage radius** used to derive coverage zones from tower locations:
  - 2G: 30km
  - 3G: 5km
  - 4G: 10km
- **All four operators are always present** in a non-empty coverage object:
  `Bouygues`, `Free`, `Orange`, `SFR`.

## OpenAPI Specifications
See the `openapi.yaml` file at top level of the project to see further detail on requests, responses and expected behaviours.

---
# Discussion with Papernest reviewer

I decided to focus on the backend here, opting out of the optional frontend to spend time in ensuring this part is done thoroughly, showing off my best practices and development style.


### Implementation Notes


- The payload has been changed from the problem sheet, to reflect better API naming and structure standards that I would follow.
- Docker was used to ensure the backend service runs the same across operating systems. More specifically this was to reduce issues when installing GIS packages which is complicated depending on the OS being used - alongside it just being good practice. 

## Future improvements
- Add typechecking, linting, coverage and formatting tooling to ensure that standards are maintained. Optimally enforced in CI to ensure code quality standards.
- I did not seem to hit the French Geocoding API's request limit, but if required, implementing some throttling for our async calls to ensure we do not get `429 `.
- Optimally our endpoint would be behind some level of authentication/ authorization system, but seemed overkill for this project. I would impement this using Django's `AuthenticationMiddleware`.
- Using an updating data source. For dynamic data we would require the introduction of some chron job to ensure our database stays up to date with coverage information - or connect directly with a database.
- Better communication around what part of the data is missing for the end user in the payload in unlikely cases where `coverage` is `{}`. Perhaps a `geocode_data_present` `True` or `False` to communicate the different between no coverage data on our side and missing data in the French GeoCode API.
