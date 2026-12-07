from scripts.seed_demo_alerts import main

if __name__ == "__main__":
    import sys

    sys.argv.append("--cleanup")
    main()
