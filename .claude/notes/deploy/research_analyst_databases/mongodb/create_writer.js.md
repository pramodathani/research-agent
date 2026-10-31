# deploy/research_analyst_databases/mongodb/create_writer.js

Added on 2026-10-31. The MongoDB image runs this script with mongosh once, when the volume is empty, logged in as the root user from `MONGO_INITDB_ROOT_USERNAME`. It reads the database, user and password from the container's environment, which `docker-compose.yml` fills from `.env`.

The user is created in the `research_analysts` database itself, which is why the address the sandbox gets ends with `?authSource=research_analysts`. It has `readWrite` and `dbAdmin` there and nothing anywhere else. `dbAdmin` lets a project create and drop indexes and collections and read their statistics; it does not allow user management.

On 2026-10-31 a sandbox test confirmed that the writer can write to `research_analysts` and that writing to another database and creating a user in `admin` are refused.
