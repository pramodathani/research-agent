const databaseName = process.env.RESEARCH_ANALYST_DATABASE_NAME;

db.getSiblingDB(databaseName).createUser({
  user: process.env.RESEARCH_ANALYST_WRITER_USERNAME,
  pwd: process.env.RESEARCH_ANALYST_MONGODB_WRITER_PASSWORD,
  roles: [
    {
      role: 'readWrite',
      db: databaseName,
    },
    {
      role: 'dbAdmin',
      db: databaseName,
    },
  ],
});
