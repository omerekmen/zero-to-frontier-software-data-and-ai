# The commands of step 6 in chapter 0.9, in order
docker compose up --detach --wait
docker compose exec db psql --username postgres --command "SELECT 6 * 7 AS answer"
docker compose exec cache redis-cli SET driver:17 "Lisbon" EX 60
docker compose exec cache redis-cli GET driver:17
docker compose down
