# Network coverage 
This project includes functionality to enable real estate agencies to get the network coverage 
for homes they are renting out.


# Local Development Setup
## Prerequisites
To run this project locally, you need to have Docker installed and be able to spin up docker containers using `docker compose` commands.

To install docker, or get more information, see '[Get Docker](https://docs.docker.com/get-started/get-docker/)' setup guide.


## Environment Variables
 
Copy the below into a local `.env` file in `network_coverage_backend` (same level as `src`)
 
```
DEBUG=True
DATABASE_URL="postgis://postgres:postgres@db:5432/coverage_db"
SECRET_KEY=django-insecure-9333p#uq!9edn7$$$)oi43*nh!&1njid)ye0h6v8d2xl6eaevn
ALLOWED_HOSTS=localhost,127.0.0.1,0.0.0.0
```
 
## Setup and Run the Network Coverage Backend

### Build the docker container
```bash
docker compose build
```
This may take a few minutes depending on your internet connection.

### Run server
To run the server in the background run:
```bash
docker compose up -d
```

Following this the backend service will be running at `localhost:8000`.

If you want to run the server in the foreground, just remove the `-d`
NOTE: You'll need to do this to see any server side logs.

Now that the service is running, perform db migrations and load coverage data from the provided csv.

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
docker compose exec backend python manage.py tests
```
